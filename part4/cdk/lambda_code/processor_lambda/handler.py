# processor_lambda/handler.py
import os
import json
import boto3
import pandas as pd
import io

s3 = boto3.client('s3')

TARGET_BUCKET = os.environ.get('TARGET_BUCKET', 'rearc-demo-bucket-yourid')
BLS_PREFIX = os.environ.get('BLS_PREFIX', 'bls/raw/')
POP_PREFIX = os.environ.get('POP_PREFIX', 'api/')

def read_s3_csv_to_df(bucket, key):
    obj = s3.get_object(Bucket=bucket, Key=key)
    data = obj['Body'].read()
    return pd.read_csv(io.BytesIO(data))

def read_s3_json_to_df(bucket, key):
    obj = s3.get_object(Bucket=bucket, Key=key)
    data = json.loads(obj['Body'].read().decode('utf-8'))
    # datausa returns structure maybe in 'data' or top-level list; normalize heuristically
    if isinstance(data, dict) and 'data' in data:
        df = pd.DataFrame(data['data'])
    elif isinstance(data, list):
        df = pd.DataFrame(data)
    else:
        # fallback: put whole JSON as single row
        df = pd.json_normalize(data)
    return df

def compute_population_stats(pop_df):
    # expects columns like 'year' and 'population' or 'Population'
    col_candidates = [c for c in pop_df.columns if c.lower() in ('population','pop')]
    year_candidates = [c for c in pop_df.columns if c.lower() in ('year',)]
    if not col_candidates or not year_candidates:
        print("Population columns not found. Columns:", pop_df.columns)
        return None
    pop_col = col_candidates[0]
    year_col = year_candidates[0]
    sub = pop_df[(pop_df[year_col]>=2013) & (pop_df[year_col]<=2018)]
    mean = sub[pop_col].mean()
    std = sub[pop_col].std()
    return {"mean": float(mean), "std": float(std)}

def compute_best_years(bls_df):
    # expects columns: series_id, year, period, value
    bls_df['value'] = pd.to_numeric(bls_df['value'], errors='coerce').fillna(0)
    grouped = bls_df.groupby(['series_id','year'], as_index=False)['value'].sum()
    idx = grouped.groupby('series_id')['value'].idxmax()
    best = grouped.loc[idx].reset_index(drop=True)
    best = best.rename(columns={'value':'best_value','year':'best_year'})
    return best

def handler(event, context):
    print("Processor Lambda invoked. Event:", json.dumps(event))
    # SQS event: parse S3 message details; sometimes S3 sends raw notification body as a string in message body
    # We will simply read the latest population.latest.json and latest BLS files for demo
    try:
        # Read population.latest.json
        pop_key = POP_PREFIX + "population.latest.json"
        pop_df = read_s3_json_to_df(TARGET_BUCKET, pop_key)
        pop_stats = compute_population_stats(pop_df)
        print("Population stats (2013-2018):", pop_stats)
    except Exception as e:
        print("Error reading population data:", e)
        pop_df = None

    try:
        # List BLS files under prefix and read those that look like CSV or data
        resp = s3.list_objects_v2(Bucket=TARGET_BUCKET, Prefix=BLS_PREFIX)
        files = [o['Key'] for o in resp.get('Contents', []) if o['Key'].split('.')[-1] in ('csv','data','txt')]
        bls_frames = []
        for k in files:
            try:
                df = read_s3_csv_to_df(TARGET_BUCKET, k)
                bls_frames.append(df)
            except Exception as e:
                print("skip file", k, "error", e)
        if bls_frames:
            bls_df = pd.concat(bls_frames, ignore_index=True)
            best = compute_best_years(bls_df)
            print("Best year per series (sample 10):")
            print(best.head(10).to_dict(orient='records'))
        else:
            print("No BLS files read.")
    except Exception as e:
        print("Error processing BLS files:", e)

    # Sample joined query for PRS30006032 Q01
    try:
        if pop_df is not None and 'year' in pop_df.columns:
            # ensure bls_df exists
            if 'bls_df' in locals():
                sel = bls_df[(bls_df['series_id']=='PRS30006032') & (bls_df['period']=='Q01')]
                if not sel.empty:
                    sel = sel[['series_id','year','period','value']].drop_duplicates()
                    # merge with pop_df
                    joined = sel.merge(pop_df, how='left', left_on='year', right_on='year')
                    print("Joined sample:")
                    print(joined.head(5).to_dict(orient='records'))
    except Exception as e:
        print("Error joined sample:", e)

    return {"status":"processed"}
