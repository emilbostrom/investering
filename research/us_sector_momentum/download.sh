#!/bin/sh
# Fetch Ken French files and S&P 500 membership history into ./data
set -e
cd "$(dirname "$0")"; mkdir -p data; cd data
for f in 49_Industry_Portfolios_daily 12_Industry_Portfolios_daily F-F_Research_Data_Factors_daily 25_Portfolios_ME_Prior_12_2 25_Portfolios_ME_Prior_1_0; do
  curl -sO "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/${f}_CSV.zip"; unzip -oq "${f}_CSV.zip"
done
[ -d repo ] || git clone -q --depth 1 https://github.com/fja05680/sp500 repo
