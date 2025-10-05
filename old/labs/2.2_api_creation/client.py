import requests
import os
import json

def connect_to_server(endpoint, url = "http://localhost:8080"):
    full_url = url.strip("/") + "/" + endpoint

    response = requests.request("GET", full_url)

    if response.status_code != 200:
        print("Error connecting to the server")

    return response

# Milestone 1
print("\n\nMilestone 1:\n")
response = connect_to_server(endpoint = "test_connectivity_M1")

json_output = response.json()

print(json_output)

# Milestone 2
print("\n\nMilestone 2:\n")
response = connect_to_server(endpoint="count_countries_M2")

json_output = response.json()
results = json_output.get('results', [{}])[0]

# Sort the country counts in descending order
sorted_list = sorted(results.items(), key=lambda x: x[1], reverse=True)

# Display the sorted list of countries with their respective counts
for index, (country, count) in enumerate(sorted_list, start=1):
    print(f"{index}: {country} ({count})")

# Milestone 3:
print("\n\nMilestone 3:\n")
response = connect_to_server(endpoint = "count_countries_M3?countries=DK,ES,GB,IE,IR,NO,NL,NZ")

json_output = response.json()
results = json_output.get('results', [{}])[0]

# Sort the countries by their count in descending order
sorted_list = sorted(results.items(), key=lambda x: x[1], reverse=True)

# Display the sorted list of countries with their respective counts
for index, (country, count) in enumerate(sorted_list, start=1):
    print(f"{index}: {country} ({count})")

# Milestone 4:
print("\n\nMilestone 4:\n")
response = connect_to_server(endpoint = "age_groups_M4")

json_output = response.json()
results = json_output.get('results', [{}])

# Mapping of age group codes to their descriptions
groups = {
    '0': 'Age <18',
    '1': 'Age 18-29',
    '2': 'Age 30-49',
    '3': 'Age 50-64',
    '4': 'Age >64'
}

# Display age group counts, defaulting to 0 if a group is not present
for group_code, description in groups.items():
    count = results[0].get(group_code, 0)
    print(f"{description}: {count}")


# Milestone 5 :
print("\n\nMilestone 5:\n")

response = connect_to_server(
    endpoint=(
        "users_M5?countries=FR,GB,IE,IR,NO,NL,NZ,TR,US"
        "&gender=female"
        "&month=01,02,03,04,05"
        "&age=30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45"
    )
)

json_output = response.json()
num_users = len(json_output.get('results', []))

print(f"NUM. USERS: {num_users}")

# Determine how many users to display, up to a maximum of 100
max_users_to_display = min(num_users, 100)

for counter, user in enumerate(json_output['results'][:max_users_to_display], start=1):
    print(f'User {counter}')
    print(f' - Name: {user["Name"]}')
    print(f' - Gender: {user["Gender"]}')
    print(f' - Age: {user["Age"]}')
    print(f' - Country: {user["Country"]}')
    print(f' - Post code: {user["Post code"]}')
    print(f' - Email: {user["Email"]}')

# Milestone 6:
print("\n\nMilestone 6:\n")

response = connect_to_server(
    endpoint=(
        "users_control_error_M6?countries=FR,GB,IE,IR,NO,NL,NZ,TR,US,IT,SW,MX"
        "&gender=women,men"
        "&month=01,05,06,12,15,23"
        "&age=30,31,32,33,34,35,36,37,38,39,40,12,15,123"
        "&city=Madrid"
    )
)

json_output = response.json()
num_users = len(json_output['results'])
print(json_output['results'])

# Milestone 7:
print(f"\n\nMilestone 7:\n")

response = connect_to_server(
    endpoint=(
        "access_token_M7?access_token=$P$BZlw7PF1j.XDezr9sUj6moCjBlSx/e0"
        "&countries=FR,GB,IE,IR,NO,NL,NZ,TR,US"
        "&user_ID=9123"
        "&gender=male,female"
        "&month=01,05,06,12"
        "&age=30,31,32,33,34,35"
    )
)

json_output = response.json()
num_users = len(json_output.get('results', []))

print(f"NUM. USERS: {num_users}")

# Determine how many users to display, up to a maximum of 100
max_users_to_display = min(num_users, 100)

for counter, user in enumerate(json_output['results'][:max_users_to_display], start=1):
    print(f'User {counter}')
    print(f' - Name: {user["Name"]}')
    print(f' - Gender: {user["Gender"]}')
    print(f' - Age: {user["Age"]}')
    print(f' - Country: {user["Country"]}')
    print(f' - Post code: {user["Post code"]}')
    print(f' - Email: {user["Email"]}')
