#!/bin/env python3

import os
import json
from datetime import datetime
import requests
import pandas as pd

API_KEY = os.getenv("OPENWEBNINJA_API_KEY")
QUERIES = [ # Add jobs here
    "junior vulnerability analyst jobs",
    "junior Security Posture Analyst jobs",
    "Associate Patch Management Analyst jobs",
    "Junior remediation engineer",
    "junior Vulnerability Assessment Analyst jobs"
]

# Docs: https://www.openwebninja.com/documentation#jsearch
# Free tier query cap = 200/mo. 3 queries twice a day for 31 days = 186, 14 below cap
# 5 queries once a day for 31 days = 155

class JobPuller:
    """ Pulls job results from OpenWebNinja JSearch API """
    def __init__(self, queries):
        self.queries = queries
        self.experience = "under_3_years_experience" # job_requirements
        self.wfh = "true" # Bool, work from home toggle
        self.posted = "3days" # today, 3days, week, month, anytime
        self.jobs = pd.DataFrame()

        self.current_page = 1
        self.reached_last_page = False
        self.cursor = ""

    def query_api(self, query):
        """ Sends get request to OpenWebNinja """
        print(f"Sending query \"{query}\" to API")
        headers = { "X-API-Key": API_KEY }
        try:
            response = requests.request(
                'GET',
                'https://api.openwebninja.com/jsearch/search-v2',
                params={
                    "query": query, 
                    "date_posted": self.posted, 
                    "work_from_home" : self.wfh,
                    "job_requirements" : self.experience,
                },
                headers=headers,
                timeout=120
                )
        except TimeoutError:
            exit()

        # Write to file for posterity and debugging TODO add datetime for logs
        with open("recent_data.json", "w", encoding="utf-8") as f:
            f.write(response.content.decode("utf-8"))

        data = response.content.decode("utf-8")
        if self.current_page == json.loads(data)["parameters"]["num_pages"]:
            self.current_page = 1
            self.reached_last_page = True
        else:
            self.current_page += 1
            self.cursor = json.loads(data)["data"]["cursor"]

        return data

    def query_api_offline(self):
        """ grab sample data """
        with open("sample_data.json", "r", encoding="utf-8") as f:
            return f.read()

    def parse_response(self, json_data):
        """ filters and preparse response data """
        json_data = json.loads(json_data)
        if json_data['status'] != "OK":
            exit()

        # Create Dataframe
        jobs = []
        for data in json_data["data"]["jobs"]: # TODO add company/description filters

            jobs.append({
                "Position" : data["job_title"],
                "Company" : f'<a href=\"{data["employer_website"]}\">{data["employer_name"]}</a>',
                "Job Type" : data["job_employment_type"],
                "Link to Apply" : f'<a target="_blank" href={data["job_apply_link"]}>Apply</a>',
                "Remote" : "Y" if data["job_is_remote"] else "N",
                "Direct Apply" : "Y" if data["apply_options"][0]["is_direct"] else "N",
                "Description" : f"""<div style=\"height:150px;line-height:3em;overflow:scroll;padding:5px;\">
                    {data["job_description"].replace("\n", "<br>")}
                    </div>"""
            })
        jobs = filter(lambda j: "train" not in j["Position"].lower(), jobs)
        self.jobs = pd.concat([self.jobs, pd.DataFrame(jobs)], ignore_index=True)

    def build_html_report(self):
        """ Converts job dataframe into html table """
        # grab css data
        with open("jobs.css", "r", encoding="utf-8") as css:
            css_data = css.read()

        html_data = f"""
        <html>
        <head>
        <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/stylesheet@0.9.1/coverage/lcov-report/base.min.css">
        <link rel="stylesheet" href="https://cdn.datatables.net/3.1.6/css/dataTables.dataTables.min.css">
        <style>{css_data}</style>
        <title>Job Search Results</title>
        </head>
        <body>
        <h2 style="text-align: center;">Job Search Results for {datetime.now().strftime("%A, %B %d, %Y at %I:%M %p")}</h2>
        {self.jobs.to_html(index_names=False, index=False, escape=False)}
        </body>
        </html>
        """
        # Write to file
        with open("./jobs.html", "w", encoding="utf-8") as html:
            html.write(html_data)


    def main(self):
        """ main function, pulls, parses, and creates html page """ 
        for q in self.queries: # Pull all queries
            self.reached_last_page = False
            while not self.reached_last_page: # Pull all pages
                self.parse_response(self.query_api(q)) # query_api_offline
        self.jobs.drop_duplicates()
        print(f"Total Jobs as of {datetime.now().strftime('%Y-%m-%d %H:%M')}: ", len(self.jobs))
        self.build_html_report()

if __name__ == "__main__":
    app = JobPuller(QUERIES)
    app.main()
