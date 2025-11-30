import pandas as pd

# URL of the CSV file (example)
url_2018 = "https://raw.githubusercontent.com/vaastav/Fantasy-Premier-League/master/data/2018-19/gws/gw1.csv"
url_2019 = "https://raw.githubusercontent.com/vaastav/Fantasy-Premier-League/master/data/2019-20/gws/gw1.csv"
url_2020 = "https://raw.githubusercontent.com/vaastav/Fantasy-Premier-League/master/data/2020-21/gws/gw1.csv"
url_2021 = "https://raw.githubusercontent.com/vaastav/Fantasy-Premier-League/master/data/2021-22/gws/gw1.csv"
url_2022 = "https://raw.githubusercontent.com/vaastav/Fantasy-Premier-League/master/data/2022-23/gws/gw1.csv"
url_2023 = "https://raw.githubusercontent.com/vaastav/Fantasy-Premier-League/master/data/2023-24/gws/gw1.csv"
url_2024 = "https://raw.githubusercontent.com/vaastav/Fantasy-Premier-League/master/data/2024-25/gws/gw1.csv"

cols_2018_19 = ["name","value"]
cols_2020_24 = ["name", "position", "team", "value"]

# Read the CSV file into a pandas DataFrame
df_2018 = pd.read_csv(url_2018, usecols=cols_2018_19, encoding="ISO-8859-1")
df_2019 = pd.read_csv(url_2019, usecols=cols_2018_19, encoding="ISO-8859-1")
df_2020 = pd.read_csv(url_2020, usecols=cols_2020_24, encoding="ISO-8859-1")
df_2021 = pd.read_csv(url_2021, usecols=cols_2020_24, encoding="ISO-8859-1")
df_2022 = pd.read_csv(url_2022, usecols=cols_2020_24, encoding="ISO-8859-1")
df_2023 = pd.read_csv(url_2023, usecols=cols_2020_24, encoding="ISO-8859-1")
df_2024 = pd.read_csv(url_2024, usecols=cols_2020_24, encoding="ISO-8859-1")

df_2018.loc[:, 'value'] = df_2018.loc[:, 'value'] / 10
df_2019.loc[:, 'value'] = df_2019.loc[:, 'value'] / 10
df_2018.loc[:, 'name'] = df_2018.loc[:, 'name'].replace("_", " ")
df_2019.loc[:, 'name'] = df_2019.loc[:, 'name'].replace("_", " ")
df_2020.loc[:, 'value'] = df_2020.loc[:, 'value'] / 10
df_2021.loc[:, 'value'] = df_2021.loc[:, 'value'] / 10
df_2022.loc[:, 'value'] = df_2022.loc[:, 'value'] / 10
df_2023.loc[:, 'value'] = df_2023.loc[:, 'value'] / 10
df_2024.loc[:, 'value'] = df_2024.loc[:, 'value'] / 10

df_2018.to_csv("../../data/prices_2018.csv", index=False)
df_2019.to_csv("../../data/prices_2019.csv", index=False)
df_2020.to_csv("../../data/prices_2020.csv", index=False)
df_2021.to_csv("../../data/prices_2021.csv", index=False)
df_2022.to_csv("../../data/prices_2022.csv", index=False)
df_2023.to_csv("../../data/prices_2023.csv", index=False)
df_2024.to_csv("../../data/prices_2024.csv", index=False)