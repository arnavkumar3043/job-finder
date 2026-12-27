import time
import requests
from geopy.geocoders import Nominatim
import re
from util.HTTPClient import HTTPClient
import asyncio
import os
from util.dbmanager import get_db_connection
from dotenv import load_dotenv
import spacy
load_dotenv()
"""
geocodio doesn't work well can't even get a result for edmonton.

Pipeline:
Take the location, remove all the extra stuff.
Check if it is in our table:
If not run it through the API thing:
If the very first one doesn't match the condition of
when we split it based on commas we don't have an exact match 
somewhere in the city, region or country we put it as None.

Should we loop through all of them?
No because then we get Chi Mynammar with a population of 1500

Should we split by spaces too?
Yes, makes it so that we don't have to remove every little thing.
Regardless of result we store it in the table

Whats good:
validify_location is really good
Whats bad:
spacy removes things like CHI, NYC. Spacy removes far too much

New plan:
1) Replace punctuations marks with spaces
2) Quick look up table which we hard code: NYC -> New York City. If for i in input string=NYC go to New York City.
3) We have another lookup table which is if word in lookup table then remove that word
4) Check DB cache ->Make sure we have "" in there initially to set to all locations =""
5) Run location processor if it returns None add each word to the list of regexes and don't add it to DB.

"""
bad_words=()
def validify_location(input_dict):
    raw_address=input_dict["text"]
    raw_address = raw_address.replace(',', ' ')
    raw_address= ' '.join(raw_address.split())
    raw_address = raw_address.split(' ')

    for i in raw_address:
        temp=input_dict["city"].lower().replace(',', ' ').split()
        if i.lower() in temp:
            return input_dict
        
    input_dict["city"]=""
    for i in raw_address:
        temp=input_dict["region"].lower().replace(',', ' ').split()
        if i.lower() in temp:
            
            return input_dict
        
    input_dict["region"]=""
    for i in raw_address:
        temp=input_dict["country"].lower().replace(',', ' ').split()
        if i.lower() in temp:
            return input_dict
    
    input_dict["country"]=""

def process_string(locations):
    abbr = {
        #EUROPE
        "UK": "United Kingdom", "GB": "United Kingdom", "ENG": "England", "SCT": "Scotland", "WLS": "Wales",
        "NIR": "Northern Ireland", "LDN": "London", "MAN": "Manchester", "BIR": "Birmingham", "IE": "Ireland",
        "DUB": "Dublin", "FR": "France", "PAR": "Paris", "LYO": "Lyon", "MRS": "Marseille",
        "BER": "Berlin", "MUC": "Munich", "HAM": "Hamburg", "FRA": "Frankfurt",
        "ES": "Spain", "MAD": "Madrid", "BCN": "Barcelona", "VAL": "Valencia", "IT": "Italy",
        "ROM": "Rome", "MIL": "Milan", "NAP": "Naples", "NL": "Netherlands", "AMS": "Amsterdam",
        "RTM": "Rotterdam", "THE": "The Hague", "CH": "Switzerland", "ZUR": "Zurich", "GVA": "Geneva",
        "BSL": "Basel", "SE": "Sweden", "STO": "Stockholm", "NO": "Norway", "OSL": "Oslo",
        "DK": "Denmark", "CPH": "Copenhagen", "FI": "Finland", "HEL": "Helsinki", "PL": "Poland",
        "WAR": "Warsaw", "CZ": "Czech Republic", "PRG": "Prague", "HU": "Hungary", "BUD": "Budapest",
        "RO": "Romania", "BUC": "Bucharest", "EU": "European Union",

        "NYC": "New York City", "NY": "New York", "LA": "Los Angeles", "SF": "San Francisco", "CHI": "Chicago",
        "PHI": "Philadelphia", "BOS": "Boston", "DC": "Washington DC", "WDC": "Washington DC", "SEA": "Seattle",
        "ATL": "Atlanta", "MIA": "Miami", "DAL": "Dallas", "HOU": "Houston", "PHX": "Phoenix",
        "SFO": "San Francisco", "LAX": "Los Angeles", "DEN": "Denver", "MIN": "Minneapolis", "MSP": "Minneapolis",
        "STL": "St. Louis", "DET": "Detroit", "CLE": "Cleveland", "PIT": "Pittsburgh", "PGH": "Pittsburgh",
        "TOR": "Toronto", "YYZ": "Toronto", "VAN": "Vancouver", "YVR": "Vancouver", "MTL": "Montreal",
        "YUL": "Montreal", "OTT": "Ottawa", "CAL": "Calgary", "YYC": "Calgary", "EDM": "Edmonton",
        "YEG": "Edmonton",

        # US States
        "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas",
        "CO": "Colorado", "CT": "Connecticut", "FL": "Florida", "GA": "Georgia",
        "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa",
        "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland",
        "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri",
        "MT": "Montana", "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey",
        "NM": "New Mexico", "NY": "New York", "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio",
        "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina",
        "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont",
        "VA": "Virginia", "WA": "Washington", "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
        "US": "United States",

        # Canadian provinces & territories
        "AB": "Alberta", "BC": "British Columbia", "MB": "Manitoba", "NB": "New Brunswick",
        "NL": "Newfoundland and Labrador", "NS": "Nova Scotia", "NT": "Northwest Territories",
        "NU": "Nunavut", "ON": "Ontario", "PE": "Prince Edward Island", "QC": "Quebec",
        "SK": "Saskatchewan", "YT": "Yukon",
    }
    for i in range(0,len(locations)):
        val=locations[i]
        val = re.sub(r"\s+", " ",re.sub(r"[^a-zA-Z\s]", " ", val))
        val = val.split()
        val = " ".join(abbr.get(v, v) for v in val)
        locations[i]=val.upper().strip()
    return locations

async def update_postgre_table(input_list):

    records = [
        (item["text"], item["city"], item["region"], item["country"])
        for item in input_list if item["country"]
    ]

    query = """
        INSERT INTO cached_locations (text, city, region, country)
        VALUES ($1, $2, $3, $4)
        ON CONFLICT (text) DO NOTHING
    """
    async with get_db_connection() as cur:
        await cur.executemany(query, records)

async def update_bad_words(input_list):
    for item in input_list:
        if item["country"]=="":
            for word in item["text"].split():
                bad_words.add(word)

    async with get_db_connection() as cur:
        query = """
        INSERT INTO bad_words (text)
        VALUES ($1)
        ON CONFLICT (text) DO NOTHING
        """
        await cur.executemany(query, [(w,) for w in bad_words])
        bad_words.clear()

async def remove_bad_words(locations):
    global bad_words
    if len(bad_words)==0:
        async with get_db_connection() as cur:
            query = """
            SELECT text
            FROM bad_words
            Where valid
            """
            results = await cur.fetch(query)    

        bad_words = set(row[0] for row in results)
        bad_words.add("") #So length !=0

    for i in range(0,len(locations)):
        locations[i] = " ".join(location for location in locations[i].split() if location not in bad_words)
    return locations

async def check_previous_location(filtered_nlp):
    async with get_db_connection() as cur:
        query = """
        SELECT input_list.text, l.city, l.region, l.country
        FROM (SELECT unnest($1::text[]) AS text) AS input_list
        LEFT JOIN cached_locations l ON l.text = input_list.text
        """
        results = await cur.fetch(query, filtered_nlp) 

    results = [dict(record) for record in results]
    for result in results:
        if result["country"]=="":
            for word in result["text"].split():
                bad_words.add(word)
    return results

async def get_locations(locations):
    "locations is expected to be unique on input"
    locations = list(locations)
    rval=[]

    locations=process_string(locations)
    locations=await remove_bad_words(locations)
    list_containing_dict_of_raw_and_filtered_location=await check_previous_location(list(set(locations)))

    o=GetLocation()
    await o.get_locations(list_containing_dict_of_raw_and_filtered_location)

    for i in range(0,len(list_containing_dict_of_raw_and_filtered_location)):
            validify_location(list_containing_dict_of_raw_and_filtered_location[i])

    await update_postgre_table(list_containing_dict_of_raw_and_filtered_location)

    for I1 in range(0,len(locations)):
        for I2 in range(0,len(list_containing_dict_of_raw_and_filtered_location)):
            if locations[I1]==list_containing_dict_of_raw_and_filtered_location[I2]["text"]:
                rval.append(list_containing_dict_of_raw_and_filtered_location[I2])
    await update_bad_words(list_containing_dict_of_raw_and_filtered_location)

    return rval

class GetLocation(HTTPClient):
    def __init__(self):
        super().__init__()

    async def get_locations(self,list_containing_dict_of_raw_and_filtered_location):
        try:
            index=[0]
            args={"index":index,"input_list":list_containing_dict_of_raw_and_filtered_location}
            await asyncio.gather(self.get_nominatin_data(**args),self.get_geoapify(**args),self.get_opencage(**args))
        finally:
            print(f"For Getting location of {len(list_containing_dict_of_raw_and_filtered_location)}")
            self.print_stats()
            await self.close()

    async def get_nominatin_data(self,index,input_list):
        previous_failed=False
        while index[0]<len(input_list):
            index_used=index[0]
            index[0]+=1
            if input_list[index_used]["country"] is not None:
                continue
            url = "https://nominatim.openstreetmap.org/search"
            headers = {'User-Agent': 'my_unique_project_name_2026'}
            params = {'q': input_list[index_used]["text"],'format': 'jsonv2','addressdetails': 1}
            
            # 2. MANDATORY: Respect the rate limit
            await asyncio.sleep(1)

            try:
                resp = await self.get(url,headers=headers,params=params)
                resp.raise_for_status()
                data = resp.json()
                previous_failed=False
            except:
                index[0]=index_used
                if previous_failed:
                    print("nominatom fully failed")
                    return
                await asyncio.sleep(1)
                previous_failed=True
                continue
            try:
                addr = data[0].get('address', {})
                
                input_list[index_used]["city"]= addr.get('city',"")
                input_list[index_used]["region"]=addr.get('state') or addr.get('province') or ""
                input_list[index_used]["country"]=addr.get('country',"")
            except:
                input_list[index_used]["city"]= ""
                input_list[index_used]["region"]=""
                input_list[index_used]["country"]=""

    async def get_geoapify(self,index,input_list, api_key=os.getenv("geo_apify_key")):
        previous_failed=False
        while index[0]<len(input_list):
            index_used=index[0]
            index[0]+=1
            if input_list[index_used]["country"] is not None:
                continue
            params = {
            "text": input_list[index_used]["text"],
            "apiKey": api_key
        }
            url="https://api.geoapify.com/v1/geocode/search"
            try:
                resp = await self.get(url,params=params)
                resp.raise_for_status()
                resp=resp.json()
                previous_failed=False
            except Exception as e:
                index[0]=index_used
                if previous_failed:
                    print(f"geoapify fully failed: {e}")
                    return
                await asyncio.sleep(1)
                previous_failed=True
                continue

            await asyncio.sleep(1)
            try:
                result = resp.get("features", [{}])[0]
                props = result.get("properties", {})

                city = props.get("city", "")
                region = props.get("state", "")
                country = props.get("country", "")
            except:
                city=""
                region=""
                country=""
            input_list[index_used]["city"] = city
            input_list[index_used]["region"] = region
            input_list[index_used]["country"] = country
            
    async def get_opencage(self,index,input_list, api_key=os.getenv("opencage_key")):
        previous_failed=False
        while index[0]<len(input_list):
            index_used=index[0]
            index[0]+=1
            if input_list[index_used]["country"] is not None:
                continue
            url = f"https://api.opencagedata.com/geocode/v1/json?q={input_list[index_used]["text"]}&key={api_key}"

            try:
                resp = await self.get(url)
                resp.raise_for_status()
                previous_failed=False
                resp=resp.json()
            except:
                index[0]=index_used
                if previous_failed:
                    print("opencage fully failed")
                    return
                await asyncio.sleep(1)
                previous_failed=True
                continue
        
            await asyncio.sleep(1) 
            try:
                result=resp['results'][0] or {}
                comp = result['components']
                city=comp.get('city') or ""
                region=comp.get('state') or ""
                country=comp.get('country') or ""
            except:
                city=""
                region=""
                country=""
            if "United States" in country:
                country="United States"
            input_list[index_used]["city"]= city
            input_list[index_used]["region"]=region
            input_list[index_used]["country"]=country
    
async def test_nominatom():
    o=GetLocation()
    test_input=[{"text":"United States","city":None,"region":None,"country":None}]
    await o.get_nominatin_data([0],test_input)
    validify_location(test_input[0])
    await o.close()
    print(test_input)

async def test_opencage():
    o=GetLocation()
    test_input=[{"text":"United States","city":None,"region":None,"country":None}]
    await o.get_opencage([0],test_input)
    validify_location(test_input[0])
    await o.close()
    print(test_input)

async def test_geoapify():
    o=GetLocation()
    test_input=[{"text":"United States","city":None,"region":None,"country":None}]
    await o.get_geoapify([0],test_input)
    validify_location(test_input[0])
    await o.close()
    print(test_input)

if __name__=="__main__":
    asyncio.run(test_opencage())

""""
Parse Pipeline: Remove Office, Onsite and '-' and numbers
Then send it into each one. We need test cases to see confidence score on output
Fail:
CHI
Pass:
NYC
EDMONTON

"""