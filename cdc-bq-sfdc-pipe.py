# Copyright 2024 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
from dotenv import load_dotenv 
from simple_salesforce import Salesforce
from google.cloud import bigquery


# Load environment variables from a .env file.
load_dotenv() 

BIGQUERY_QUERY_FILE = "cdc_customer_query.sql"

# Load credentials from environment variables.
SF_USERNAME = os.environ.get("SF_USERNAME") 
SF_PASSWORD = os.environ.get("SF_PASSWORD")
SF_SECURITY_TOKEN = os.environ.get("SF_SECURITY_TOKEN")
SF_CONSUMER_KEY = os.environ.get("SF_CONSUMER_KEY")
SF_CONSUMER_SECRET = os.environ.get("SF_CONSUMER_SECRET")


def query_bigquery_records(query: str) -> list:
    """
    Executes a query against BigQuery and returns the results as a list of dictionaries.

    Args:
        query: The SQL query string to execute.

    Returns:
        A list of dictionaries, where each dictionary represents a row from the query results.
    """
    try:
        client = bigquery.Client()
        query_job = client.query(query)
        results = query_job.result()  # Waits for the job to complete.

        # Convert the results to a list of dictionaries for easy mapping.
        records = [dict(row) for row in results]
        return records
    except Exception as e:
        print(f"An error occurred while querying BigQuery: {e}")
        return []



FIELD_MAPPING = {
    "customer_id": "BigQuery_Customer_ID__c",  # Maps to the Account's PK
    "first_name": "Name",  # Maps to the Account's first name (Person Account)
    "email": "Email_c__c",  # Maps to the Account's email (Person Account)
    "phone_number": "Phone",  # Maps to the Account's phone number
    "customer_status": "Active__c",  # Maps to the customer's status
}

def read_sql_query(file_path: str) -> str:
    """Reads the SQL query from an external file."""
    try:
        with open(file_path, "r") as f:
            query = f.read()
        return query
    except FileNotFoundError:
        print(f" Error: Query file not found at {file_path}")
        raise
    except Exception as e:
        print(f" Error reading query file: {e}")
        raise


def map_fields_to_salesforce_payload(bigquery_record: dict) -> dict:
    """
    Takes a dictionary representing a BigQuery record and maps it
    to a dictionary formatted for a Salesforce Account API payload.

    Args:
        bigquery_record: A dictionary with keys that match the BigQuery field names.

    Returns:
        A dictionary with keys that match the Salesforce API field names.
    """
    salesforce_payload = {}
    for bigquery_field, salesforce_field in FIELD_MAPPING.items():
        if bigquery_field in bigquery_record:
            # Map the value from the BigQuery record to the Salesforce payload.
            salesforce_payload[salesforce_field] = bigquery_record[bigquery_field]
    return salesforce_payload


def main():
    """Main function to run the data sync process."""
    # Authenticate with Salesforce
    sf = Salesforce(
        username=SF_USERNAME,
        password=SF_PASSWORD,
        security_token=SF_SECURITY_TOKEN,
        consumer_key=SF_CONSUMER_KEY,
        consumer_secret=SF_CONSUMER_SECRET,
    )

    bigquery_query = read_sql_query(BIGQUERY_QUERY_FILE)
    # Query the BigQuery table to get the latest records.
    print("Querying BigQuery for records...")
    bigquery_records = query_bigquery_records(bigquery_query)

    print("BigQuery Records Fetched:")
    print(bigquery_records)

    all_salesforce_payloads = []

    if not bigquery_records:
        print("\nNo records found to process.")
        return

    print("\nMapping records to Salesforce API Payloads...")
    for record in bigquery_records:
        sfdc_payload = map_fields_to_salesforce_payload(record)
        all_salesforce_payloads.append(sfdc_payload)

    print("Salesforce Payloads to be upserted:")
    print(all_salesforce_payloads)

    print("\nStarting Salesforce Bulk API upsert job...")
    job = sf.bulk.Account.upsert(all_salesforce_payloads, "BigQuery_Customer_ID__c")
    print("Bulk upsert job result:", job)


if __name__ == "__main__":
    main()
