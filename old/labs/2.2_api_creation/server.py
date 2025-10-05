from http.server import BaseHTTPRequestHandler, HTTPServer
import os
import json
import pandas as pd
from collections import Counter

#You should not change this lines.
#They define the parameters required to run the server.
hostName = "localhost"
serverPort = 8080

#MILESTONE 1
# endpoint => http://localhost:8080/test_connectivity_M1

#You just need to test the connectivity that returns the following JSON
#{"results": [{"Connectivity": "OK"}]}

#JSON TO DISPLAY IN CLIENT:
#{"results": [{"Connectivity": "OK"}]}

def test_connectivity_M1(text):
    results = {}
    json_result={}
    array = []
    json_result['Connectivity']="OK"
    array.append(json_result)
    results['results'] = array
    api_answer=json.dumps(results, ensure_ascii=False)
    output_code=200
    return api_answer,output_code




#MILESTONE 2
#endpoint => http://localhost:8080/count_countries_M2
#Country Count. Provide the number of entries per country
#in the dataset in a sorted way. First the most frequent country.
#TEXT TO DISPLAY IN CLIENT:
# 1: TR(317)
# 2: DE(317)
# 3: NO(315)
# 4: BR(312)
# 5: IR(311)
# 6: CA(297)
# 7: FR(297)
# 8: CH(296)
# 9: IE(293)
# 10: DK(290)
# 11: NZ(288)
# 12: AU(285)
# 13: ES(281)
# 14: GB(278)
# 15: NL(276)
# 16: FI(276)
# 17: US(271)

def country_count_M2(text):
    results = {}
    json_result={}
    array = []

    file = pd.read_json('json_rand_users_5000.json', lines=True)
    c = [i['nat'] for i in file['results'][0]]
    json_result = Counter(c)

    #json_result=file['results'][0][0] # first instance

    array.append(json_result)
    results['results'] = array
    api_answer=json.dumps(results, ensure_ascii=False)
    output_code=200
    return api_answer,output_code



#MILESTONE 3
#endpoint=>http://localhost:8080/count_countries_M3?countries=DK,ES,GB,IE,IR,NO,NL,NZ

#It is the same than before but in case it just returns the result for the provided countries.
#The list of available countries in the raduser API (field nat) is:
#AU, BR, CA, CH, DE, DK, ES, FI, FR, GB, IE, IR, NO, NL, NZ, TR, US
#If not countries parameter is provided you have to provide the results for all the countries
#NOTE: NO NEED TO IMPLEMENT CONTROL OF ERRORS

#TEXT TO DISPLAY IN CLIENT THAT ONLY CONSIDERS THE COUNTRIES IN THE QUERY:
# 1: NO(315)
# 2: IR(311)
# 3: IE(293)
# 4: DK(290)
# 5: NZ(288)
# 6: ES(281)
# 7: GB(278)
# 8: NL(276)

def country_count_M3(text):

    results = {}
    json_result={}
    array = []

    file = pd.read_json('json_rand_users_5000.json', lines=True)
    find_query = text.find('countries=')

    if find_query == -1:
        # If no countries filter is provided, get all 'nat' values from the data
        c = [i['nat'] for i in file['results'][0]]

    else:
        # Extract the list of specified countries
        pos_start = find_query+len('countries=')
        countries = text[pos_start:].split(',')
        c = [i['nat'] for i in file['results'][0] if i['nat'] in countries]

    json_result = Counter(c)
    array.append(json_result)
    results['results'] = array
    api_answer=json.dumps(results, ensure_ascii=False)
    output_code=200
    return api_answer,output_code



#MILESTONE 4
#endpoint=>http://localhost:8080/age_groups_M4
#You need to deliver the number of users in the data set
#within the following age groups: <18, 18-29, 30-49, 50-64, >64.

#ANSWER IN CLIENT
# Age <18: 0
# Age 18-29: 634
# Age 30-49: 1762
# Age 50-64: 1452
# Age >64: 1152

def age_groups_M4(text):

    results = {}
    json_result={}
    array = []

    file = pd.read_json('json_rand_users_5000.json', lines=True)
    groups = [age_grouping(int(data['dob']['age'])) for data in file['results'][0]]
    json_result = Counter(groups)

    array.append(json_result)
    results['results'] = array
    api_answer=json.dumps(results, ensure_ascii=False)
    output_code=200
    return api_answer,output_code

def age_grouping(age):
    if age < 18:
        return 0
    elif age >= 18 and age <= 29:
        return 1
    elif age >= 30 and age <= 49:
        return 2
    elif age >= 50 and age <= 64:
        return 3
    else:
        return 4

#MILESTONE 5
#endpoint => http://localhost:8080/users_M5?countries=FR,GB,IE,IR,NO,NL,NZ,TR,US&gender=female&month=01,02,03,04,05&age=30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45

## SEPARAR POR '?'

#You need to find users meeting the list of parameters in the query.
#The query should work with 1, 2, 3 or 4 of the fields combined in whatever

#countries=AU,BR,CA,CH,DE,DK,ES,FI,FR,GB,IE,IR,NO,NL,NZ,TR,US  [use the nat field for this] (if not defined consider all countries)
#gender=male,female (if not used consider all genders)
#month= 01,02,03,04,05,06,07,08,09,10,11,12 (if not used consider all the months)
#age:Any value between 18 and 99 (if not used consider all ages)

#NOTE1: IT IS NOT NEEDED TO DO CONTROL ERRORS.
#NOTE2: You need to provide the total number of users and the 100 first users in the JOSN as follows:
#NOTE3: some times the query selection my obtain less than 100 users then print all of them

#TEXT TO DISPLAY IN CLIENT:

# NUM. USERS:165
# User 1:
# 	-Name: Linne Hoogkamer
# 	-Gender: female
# 	-Age: 40
# 	-Country: Netherlands
# 	-Postcode: 42173
# 	-Email: linne.hoogkamer@example.com
# User 2:
# 	-Name: Enola Martin
# 	-Gender: female
# 	-Age: 43
# 	-Country: France
# 	-Postcode: 93894
# 	-Email: enola.martin@example.com
# User 3:
# 	-Name: Mathilda Skjevik
# 	-Gender: female
# 	-Age: 42
# 	-Country: Norway
# 	-Postcode: 6630
# 	-Email: mathilda.skjevik@example.com
# User 4:
# 	-Name: Valentine Thomas
# 	-Gender: female
# 	-Age: 35
# 	-Country: France
# 	-Postcode: 84452
# 	-Email: valentine.thomas@example.com
#.....
#.....
#.....
#User 100:
# 	-Name: Cecilia Asphaug
# 	-Gender: female
# 	-Age: 42
# 	-Country: Norway
# 	-Postcode: 5052
# 	-Email: cecilia.asphaug@example.com

def users_M5(text):
    results = {}
    json_result={}
    array = []

    file = pd.read_json('json_rand_users_5000.json', lines=True)
    pos_query = text.find("?")+1
    query = text[pos_query:]

    default_countries = ['AU', 'BR', 'CA', 'CH', 'DE', 'DK', 'ES', 'FI', 'FR', 'GB', 'IE', 'IR', 'NO', 'NL', 'NZ', 'TR', 'US']
    default_gender = ['male', 'female']
    default_month = [str(i).zfill(2) for i in range(1, 13)]
    default_age = [str(i) for i in range(18, 100)]

    params = query.split("&")
    filters = {
        'countries': default_countries,
        'gender': default_gender,
        'month': default_month,
        'age': default_age
    }

    for param in params:
        key_value = param.split('=')
        if len(key_value) == 2 and key_value[0] in filters:
            filters[key_value[0]] = key_value[1].split(',')

    users = []
    for u in file['results'][0]:
        if (u['nat'] in filters['countries'] and
                u['gender'] in filters['gender'] and
                u['dob']['date'][5:7] in filters['month'] and
                str(u['dob']['age']) in filters['age']):
            new_user = {
                'Name': f"{u['name']['first']} {u['name']['last']}",
                'Gender': u['gender'],
                'Age': u['dob']['age'],
                'Country': u['location']['country'],
                'Post code': u['location']['postcode'],
                'Email': u['email']
            }
            users.append(new_user)

    results['results'] = users

    api_answer=json.dumps(results, ensure_ascii=False)
    output_code=200
    return api_answer,output_code

#MILESTONE 6
#We have to repeat the same exercise than in M5 but this time we need to implement control error
#FORMAT CONTROL:
# Countries: If a country is not in the available list. Generate an error and inform the user which country(s) is(are) wrong with a mesasge
# Gender: If a gender is not in the list of genders. Generate an error and inform the user which gender(s) is(are) wrong with a message
# Month: If the month is not a valid value (e.g., 15). Generate an error and inform the user which month(s) is(are) wrong with a message
# Age: if the age is not in the range 18-99 it is a wrong value. Generate an error and inform the user which age(s) is(are) wrong with a message
# Field: If after ? there is an field (e.g., extra_field) different that countries, gender, age and month report the error.
# The output message should be json file with an error per category including all the wrong values employed.
#
#NOTES:
#1- The succeed of the process should report a status code 200.
#2- The failure of the process due to an error should report the status 400 (Bad request)
#3- You need to include all the errors so you should not stop the verification of the format when you find the first error.

#TEXT TO DISPLAY IN CLIENT (it is assumed all errors are present in the created json based on the following request: )

#JOSN output
#{"results": [{"Country Error": "The following country IDs are not supported: IT,SW,MX",
#"Gender Error": "The following gender options are not supported: women,men",
#"Month Error": "The following month options are not supported: 15,23",
#"Age Error": "The following month options are not supported: 12,15,123",
#"Field Error": "The following fields are not valid: city"}]}

#IF THERE IS AN ERROR ONLY IN 1 or 2 FIELDS THE JSON SHOULD ONLY INCLUDE THOSE ERRORS

def users_control_error_M6(text):

    results = {}
    json_result={}
    array = []

    file = pd.read_json('json_rand_users_5000.json', lines=True)
    pos_query = text.find("?")+1 #split the query into the parameters
    query = text[pos_query:]

    params = query.split("&")
    all_countries=['AU','BR','CA','CH','DE','DK','ES','FI','FR','GB','IE','IR','NO','NL','NZ','TR','US']
    all_genders=['male','female']
    all_months=[ '01','02','03','04','05','06','07','08','09','10','11','12']
    all_ages=[str(i) for i in range(18,100)]

    errors = {}

    for param in params:
        if param.find('countries')!=-1: #If the country is set to be some specific
            pos = param.find('countries=')+len('countries=')
            countries = param[pos:].split(',') #obtain the country
            invalid_countries = [c for c in countries if c not in all_countries]
            if len(invalid_countries) != 0: # there are invalid countries
                errors["Country Error"] = "The following country IDs are not supported: {}".format(", ".join(invalid_countries))
        else:
            countries = all_countries  # no restriction for countries

        if param.find('gender')!=-1: #for the specific genders
            pos = param.find('gender=')+len('gender=')
            gender = param[pos:].split(',')
            invalid_genders = [g for g in gender if g not in all_genders] #obtain the gender
            if len(invalid_genders) != 0: # there are invalid genders
                errors["Gender Error"] = "The following gender options are not supported: {}".format(", ".join(invalid_genders))
        else:
            gender = all_genders  # no restriction for gender

        if param.find('month')!=-1:
            pos = param.find('month=')+len('month=')
            month = param[pos:].split(',')
            invalid_months = [m for m in month if m not in all_months]
            if len(invalid_months) != 0: # there are invalid genders
                errors["Month Error"] = "The following month options are not supported: {}".format(", ".join(invalid_months))
        else:
            month = all_months  # no restriction for month

        if param.find('age')!=-1:
            pos = param.find('age=')+len('age=')
            age = param[pos:].split(',')
            invalid_ages = [a for a in age if a not in all_ages]
            if len(invalid_ages) != 0: # there are invalid ages
                errors["Age Error"] = "The following age options are not supported: {}".format(", ".join(invalid_ages))
        else:
            age = all_ages  # no restriction for age

        eq_pos = param.find('=')
        field = param[:eq_pos]
        invalid_fields = []
        if field!='countries' and field!='gender' and field!='month' and field!='age':
            print(field)
            invalid_fields.append(field)

    if len(invalid_fields) != 0: # there are invalid fields
        errors["Field Error"] = "The following fields are not valid: {}".format(str(invalid_fields))

    if len(errors.keys()) == 0: # no errors
        users = []
        for u in file['results'][0]:
            new_user = {}

            if u['nat'] in countries and u['gender'] in gender and u['dob']['date'][5:7] in month and str(u['dob']['age']) in age:
                new_user['Name'] = u['name']['first'] + ' ' + u['name']['last']
                new_user['Gender'] = u['gender']
                new_user['Age'] = u['dob']['age']
                new_user['Country'] = u['location']['country']
                new_user['Post code'] = u['location']['postcode']
                new_user['Email'] = u['email']

            if len(new_user.keys()) != 0:
                users.append(new_user)

        results['results'] = users
        output_code = 200

    else:
        results['results'] = errors
        output_code = 400

    #array.append(json_result)
    #results['results'] = array
    api_answer=json.dumps(results, ensure_ascii=False)
    return api_answer,output_code

#MILESTONE 7
#endpoint => http://localhost:8080/access_token_M7?access_token=$P$BZlw7PF1j.XDezr9sUj6moCjBlSx/e0&countries=FR,GB,IE,IR,NO,NL,NZ,TR,US
#&user_ID=9123&gender=male,female&month=01,05,06,12&age=30,31,32,33,34,35

#We have to repeat the same exercise than in M5 but this time we need to controll whether the userID and access token are correct.
#To this end we will use a query as follow where the access token parameter appears as another field. But it is a compulsory field.
#So we basically need to verify if the access token is there and if so we call the M6 endpoint.
#The URL will look like as follow:
#http://localhost:8080/access_token_M7?userID=127821&access_token=XXASJasnsna?.12123jk2amsass?&countries=FR,ES&age=18,19,20,21,22&gender=male
#You need to validate the user ID and access token in the list of valids access tokens.


#TEXT OTPIONS TO DISPLAY IN CLIENT FOR ERRORS (if access token and user ID correct then deliver answer associated to M6)

#1- No fields included (could be one of them or both of them)
#{"results": [{"user_ID Error": "user_ID field not included in the parameters.",
#"Access_Token Error": "Access_Token field not included in the parameters."}]}

#2- UserID does not exist
#{"results": [{"user_ID Error": "user_ID 2131 not found in the database."}]}

#3- User ID exists but access_token wrong
#{"results": [{"access_token Error": "access_token 7423hjmn23nsd.121 wrong for the userID 9123"}]}

def access_token_M7(text):

    results = {}
    json_result={}
    array = []

    file = pd.read_json('json_rand_users_5000.json', lines=True)
    csv = pd.read_csv('file_access_token_M7.csv', sep = ";", header = 0)
    users_id = list(csv.User_ID)
    Access_Tokens = list(csv.Access_Token)

    pos_query = text.find("?")+1
    query = text[pos_query:]

    params = query.split("&")
    all_countries=['AU','BR','CA','CH','DE','DK','ES','FI','FR','GB','IE','IR','NO','NL','NZ','TR','US']
    all_genders=['male','female']
    all_months=[ '01','02','03','04','05','06','07','08','09','10','11','12']
    all_ages=[str(i) for i in range(18,100)]
    id_ = None
    access_token_ = None

    errors = {}


    for param in params:
        if param.find('countries')!=-1: #If the country is set to be some specific
            pos = param.find('countries=')+len('countries=')
            countries = param[pos:].split(',') #obtain the country
            invalid_countries = [c for c in countries if c not in all_countries]
            if len(invalid_countries) != 0: # there are invalid countries
                errors["Country Error"] = "The following country IDs are not supported: {}".format(str(invalid_countries))
        else:
            countries = all_countries  # no restriction for countries

        if param.find('gender')!=-1: #for the specific genders
            pos = param.find('gender=')+len('gender=')
            gender = param[pos:].split(',')
            invalid_genders = [g for g in gender if g not in all_genders] #obtain the gender
            if len(invalid_genders) != 0: # there are invalid genders
                errors["Gender Error"] = "The following gender options are not supported: {}".format(str(invalid_genders))
        else:
            gender = all_genders  # no restriction for gender

        if param.find('month')!=-1:
            pos = param.find('month=')+len('month=')
            month = param[pos:].split(',')
            invalid_months = [m for m in month if m not in all_months]
            if len(invalid_months) != 0: # there are invalid genders
                errors["Month Error"] = "The following month options are not supported: {}".format(str(invalid_months))
        else:
            month = all_months  # no restriction for month

        if param.find('age')!=-1:
            pos = param.find('age=')+len('age=')
            age = param[pos:].split(',')
            invalid_ages = [a for a in age if a not in all_ages]
            if len(invalid_ages) != 0: # there are invalid ages
                errors["Age Error"] = "The following age options are not supported: {}".format(str(invalid_ages))
        else:
            age = all_ages  # no restriction for age

        if param.find('user_ID')!=-1:
            pos = param.find('user_ID=')+len('user_ID=')
            id_ = param[pos:].split(',')[0]
        if param.find('access_token')!=-1:
            pos = param.find('access_token=')+len('access_token=')
            access_token_ = param[pos:].split(',')[0]

        eq_pos = param.find('=')
        field = param[:eq_pos]
        invalid_fields = []
        if field!='countries' and field!='gender' and field!='month' and field!='age' and field!='user_ID' and field!='access_token':
            print(field)
            invalid_fields.append(field)

    if len(invalid_fields) != 0: # there are invalid fields
        errors["Field Error"] = "The following fields are not valid: {}".format(str(invalid_fields))


    if id_ is None or access_token_ is None: # Some authentication parameter is not provided
        if id_ is None:
            errors["user_ID Error"] = "user_ID field not included in the parameters"

        if access_token_ is None:
            errors['access_token Error'] = "access_token field not included in the parameters"

    elif int(id_) not in users_id:
        errors["user_ID Error"] = "user_ID {} not found in the database.".format(id_)

    elif access_token_ not in Access_Tokens: # Not in database
        errors["access_token Error"] = ("access_token {} wrong for the userID {}").format(access_token_, id_)

    elif users_id.index(int(id_)) != Access_Tokens.index(access_token_):  # In database but does not correspond to that user
        errors["access_token Error"] = ("access_token {} wrong for the userID {}").format(access_token_, id_)

    else:

        users = []

        for u in file['results'][0]:
            new_user = {}

            if u['nat'] in countries and u['gender'] in gender and u['dob']['date'][5:7] in month and str(u['dob']['age']) in age:
                new_user['Name'] = u['name']['first'] + ' ' + u['name']['last']
                new_user['Gender'] = u['gender']
                new_user['Age'] = u['dob']['age']
                new_user['Country'] = u['location']['country']
                new_user['Post code'] = u['location']['postcode']
                new_user['Email'] = u['email']

            if len(new_user.keys()) != 0:
                users.append(new_user)

    if len(errors) == 0:
        results['results'] = users
    else:
        array.append(errors)
        results['results'] = array
    api_answer=json.dumps(results, ensure_ascii=False)
    output_code=200
    return api_answer,output_code

class MyServer(BaseHTTPRequestHandler):
    def do_GET(self):
        end_point=self.path

        if(end_point.startswith("/test_connectivity_M1")):
            api_answer,output_code= test_connectivity_M1(end_point)

        elif(end_point.startswith("/count_countries_M2")):
            api_answer,output_code= country_count_M2(end_point)


        elif(end_point.startswith("/count_countries_M3")):
            api_answer,output_code= country_count_M3(end_point)


        elif(end_point.startswith("/age_groups_M4")):
            api_answer,output_code= age_groups_M4(end_point)


        elif(end_point.startswith("/users_M5")):
            api_answer,output_code= users_M5(end_point)

        elif(end_point.startswith("/users_control_error_M6")):
            api_answer,output_code= users_control_error_M6(end_point)

        elif(end_point.startswith("/access_token_M7")):
            api_answer,output_code= access_token_M7(end_point)


        else:
            results = {}
            json_error={}
            array = []
            json_error['Endpoint Error']="The provided endpoint does not exist."
            array.append(json_error)
            results['results'] = array
            api_answer=json.dumps(results, ensure_ascii=False)
            output_code=400

        self.send_response(output_code)
        self.send_header("Content-type", "text/json")
        self.end_headers()
        self.wfile.write(bytes(api_answer, "utf-8"))

if __name__ == "__main__":
    webServer = HTTPServer((hostName, serverPort), MyServer)
    print("Server started http://%s:%s" % (hostName, serverPort))

    try:
        webServer.serve_forever()
    except KeyboardInterrupt:
        pass

    webServer.server_close()
    print("Server stopped.")
