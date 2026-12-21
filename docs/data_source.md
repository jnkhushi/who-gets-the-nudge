# Data source

**Kevin Hillstrom, "The MineThatData E-Mail Analytics and Data Mining Challenge", 20 March 2008.**

- Announcement and column definitions: https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html
- File: http://www.minethatdata.com/Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv
- Downloaded 21 December 2026; 3,964,977 bytes; 64,000 rows, 12 columns
- SHA-256 `0e5893329d8b93cefecc571777672028290ab69865718020c78c7284f291aece`, checked on every load

The announcement invites anyone to analyse the file but states no licence. The raw file is therefore not in this repository;
`src/get_data.py` fetches it from the publisher. `reports/policy_cells.csv` holds only counts of customers by group and spend value.

| Column | Meaning (publisher) | Role |
|---|---|---|
| `recency` | Months since last purchase | Pre-send |
| `history`, `history_segment` | Dollars spent in the past year, exact and banded | Pre-send |
| `mens`, `womens` | 1 if the customer bought that line in the past year | Pre-send |
| `zip_code` | Urban, suburban or rural | Pre-send |
| `newbie` | 1 if new in the past twelve months | Pre-send |
| `channel` | Channels purchased from in the past year | Pre-send |
| `segment` | Email received: men's, women's or none | Assignment |
| `visit`, `conversion`, `spend` | Visited, bought, and dollars spent in the following two weeks | Outcome |
