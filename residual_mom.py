from tracemalloc import start
import yfinance as yf
from sklearn.linear_model import LinearRegression
import pandas as pd
import numpy as np
from scipy.stats import rankdata
import statistics

# Define the stock symbol and time period of interest

stocks = ["4C.ST", "AAK.ST", "ABB.ST", "ABSO.ST", "ACAD.ST", "ALIF-B.ST", "ANOD-B.ST", "ADDT-B.ST", "ADDV-B.ST", "ADTR.ST", "AFRY.ST", "AGES-B.ST", "ALFA.ST", "ALIG.ST", "ALLIGO-B.ST", "AMBEA.ST", "AQ.ST", "ARP.ST", "ARISE.ST", "ARJO-B.ST", "ARPL.ST", "ASSA-B.ST", "AZN.ST", "ATCO-A.ST", "ATT.ST", "ALIV-SDB.ST", "AWRD.ST", "AXFO.ST", "B3.ST", "BACTI-B.ST", "BALCO.ST", "BEGR.ST", "BEIA-B.ST", "BERG-B.ST", "BRG-B.ST", "BETS-B.ST", "BETCO.ST", "BILI-A.ST", "BILL.ST", "BIOA-B.ST", "BIOG-B.ST", "BIOT.ST", "BORG.ST", "BOKUS.ST", "BOL.ST", "BOOZT.ST", "BRAV.ST", "BRE2.ST", "BTS-B.ST", "BUFAB.ST", "BULTEN.ST", "BFG.ST", "CAG.ST", "CAMX.ST", "CTM.ST", "CEVI.ST", "CHECK.ST", "CINT.ST", "CLAS-B.ST", "CLA-B.ST", "CS.ST", "CX.ST", "COIC.ST", "COOR.ST", "CRAD-B.ST", "CTT.ST", "DE.ST", "DEDI.ST", "DOM.ST", "DUNI.ST", "DURC-B.ST", "DUST.ST", "ELAN-B.ST", "EPRO-B.ST", "EKTA-B.ST", "ELOS-B.ST", "ELTEL.ST", "EMBRAC-B.ST", "EG7.ST", "ENEA.ST", "ENQ.ST", "EPEN.ST", "EPI-B.ST", "ERIC-B.ST", "ESSITY-B.ST", "EVO.ST", "EWRK.ST", "EXS.ST", "FAG.ST", "FG.ST", "FOI-B.ST", "FNM.ST", "FIRE.ST", "FMM-B.ST", "FPIP.ST", "FNOX.ST", "FRACTL.ST", "G5EN.ST", "GIGSEK.ST", "GENO.ST", "GETI-B.ST", "GREEN.ST", "GRNG.ST", "HANZA.ST", "HAYPP.ST", "HEM.ST", "HM-B.ST", "HEXA-B.ST", "HTRO.ST", "HPOL-B.ST", "HMS.ST", "HOLM-B.ST", "HUM.ST", "HUMBLE.ST", "HUSQ-B.ST", "IAR-B.ST", "INDT.ST", "INISS-B.ST", "INSTAL.ST", "IPCO.ST", "INWI.ST", "IVSO.ST", "ITAB.ST", "ITECH.ST", "JETPAK.ST", "KABE-B.ST", "KAMBI.ST", "KAR.ST", "KIND-SDB.ST", "KJELL.ST", "KNOW.ST", "LAGR-B.ST", "LIME.ST", "LIAB.ST", "LOOMIS.ST", "LUC.ST", "LUG.ST", "LUMI.ST", "LYKO-A.ST", "MAHA-A.ST", "MAVEN.ST", "MCAP.ST", "MCOV-B.ST", "MEKO.ST", "MNTC.ST", "MSAB-B.ST", "MSON-B.ST", "TIGO-SDB.ST", "MIPS.ST", "MTG-B.ST", "MMGR-B.ST", "MTRS.ST", "MYCR.ST", "NCAB.ST", "NCC-B.ST", "NMAN.ST", "NETI-B.ST", "NETEL.ST", "NEWA-B.ST", "NIBE-B.ST", "NIL-B.ST", "NOKIA-SEK.ST", "NOLA-B.ST", "NPAPER.ST", "NWG.ST", "NORB-B.ST", "NORVA.ST", "NOTE.ST", "NTEK-B.ST", "OEM-B.ST", "ORRON.ST", "OX2.ST", "PDX.ST", "PAX.ST", "PSCAND.ST", "PREV-B.ST", "PRIC-B.ST", "PACT.ST", "PROB.ST", "PROF-B.ST", "PRFO.ST", "RAKE.ST", "RAY-B.ST", "REJL-B.ST", "RVRC.ST", "RROS.ST", "RUG.ST", "SAAB-B.ST", "SAND.ST", "SAS.ST", "SCA-B.ST", "SCST.ST", "SHOT.ST", "BIOGAS.ST", "SDIP-B.ST", "SECT-B.ST", "SECU-B.ST", "SENS.ST", "SNM.ST", "SINCH.ST", "SINT.ST", "SKA-B.ST", "SKF-B.ST", "SKIS-B.ST", "SKOLON.ST", "SKMO.ST", "SLEEP.ST", "SOF-B.ST", "SSAB-B.ST", "STAR-B.ST", "STIL.ST", "SF.ST", "STE-R.ST", "STORY-B.ST", "SVIK.ST", "SUS.ST", "SWEC-B.ST", "SVED-B.ST", "SECARE.ST", "SOBI.ST", "SYNSAM.ST", "SYSR.ST", "TEL2-B.ST", "TELIA.ST", "TEQ.ST", "TETY.ST", "THULE.ST", "THUNDR.ST", "TIETOS.ST", "TDVOX.ST", "TRANS.ST", "8TRA.ST", "TREL-B.ST", "TROAX.ST", "TRUE-B.ST", "UPSALE.ST", "VBG-B.ST", "VERT-B.ST", "VSSAB-B.ST", "VIMIAN.ST", "VIT-B.ST", "VITR.ST", "VIVA.ST", "VOLV-B.ST", "VOLCAR-B.ST", "XANO-B.ST", "XVIVO.ST", "ZZ-B.ST"]
stock_index = "^OMXSPI"
cop_index = "^OMXCCAPGI"
oslo_index = "OSEBX.OL"
stocks.append(stock_index)
stocks.append(cop_index)
stocks.append(oslo_index)

stock_data = {}
returns = {}
for symbol in stocks:
    try:
        data = yf.download(tickers = symbol,  # list of tickers
                period = "780d",         # time period
                interval = "1d",       # trading interval
                prepost = False,       # download pre/post market hours data?
                repair = True,) 
    except:
        continue
    stock_data[symbol] = data
    # Calculate the daily returns
    returns[symbol] = stock_data[symbol]["Adj Close"].pct_change().dropna()

stock_index_return = returns[stock_index].values.reshape(-1, 1)
cop_index_return = returns[cop_index].values.reshape(-1, 1)
oslo_index_return = returns[oslo_index].values.reshape(-1, 1)

# Fit the linear regression model
models = {}
residual_momentum = {}
for stock in stocks:
    y = returns[stock]
    if len(stock.split('.')) == 1:
      pass  
    elif stock.split('.')[1] == 'ST':
        index_return = stock_index_return
    elif stock.split('.')[1] == 'CO':
        index_return = cop_index_return
    else:
        index_return = oslo_index_return

    max_days = min(len(y),len(index_return))
    model = LinearRegression().fit(index_return[-max_days:], y[-max_days:])
    models[stock] = model

    # Print the coefficients
    print(f"Stock: {stock}")
    print("Intercept:", model.intercept_)
    print("Slope:", model.coef_[0])
    print("-" * 50)

for stock in stocks:
    if len(stock.split('.')) == 1:
      pass  
    elif stock.split('.')[1] == 'ST':
        index = stock_index
    elif stock.split('.')[1] == 'CO':
        index = cop_index
    else:
        index = oslo_index
    # Merge stock and index data
    merged_data = pd.concat([returns[stock], returns[index]], axis=1, join="inner")

    # Calculate residual momentum over 3-month, 6-month, and 12-month periods
    residual_return = 0
    residual_momentum[stock] = {}
    for i in [21*3, 21*6, 21*12]:
        end_date = merged_data.index[-1].strftime("%Y-%m-%d")
        if len(merged_data) < i:
            residual_momentum[stock][i] = -100
            continue
        else:
            start_date = merged_data.index[-i].strftime("%Y-%m-%d")

        common_dates = returns[stock].index.intersection(returns[index].index)

        # Get actual stock return over the period
        actual_returns =  returns[stock][common_dates]

        # Get predicted stock return based on regression model
        X_pred = returns[index].loc[common_dates].values.reshape(-1, 1)
        y_pred = models[stock].predict(X_pred)
        daily_residual_return = (actual_returns - y_pred)
        total_residual_return = np.sum(daily_residual_return)/statistics.stdev(daily_residual_return)

        # Calculate residual momentum
        residual_momentum[stock][i] = total_residual_return

# Initialize the percentiles dictionary
percentiles = {}

# Iterate through the keys of the sub-dictionaries
for key2 in residual_momentum[list(residual_momentum.keys())[0]].keys():

    # Initialize the list of values for the current key
    values = []

    # Extract the values for the current key from each sub-dictionary
    for key1 in residual_momentum.keys():
        value = residual_momentum[key1][key2]
        values.append(value)

    # Sort the values in ascending order
    values_sorted = sorted(values)

    # Calculate the percentile rank of each value
    for key1 in residual_momentum.keys():
        value = residual_momentum[key1][key2]
        percentile_rank = rankdata(values_sorted, method='max')[values_sorted.index(value)] / len(values_sorted)
        if key1 not in percentiles:
            percentiles[key1] = {}
        percentiles[key1][key2] = percentile_rank

# Create an empty dictionary to store the sums
residual_moms_dict = {}

# Loop through all the sub-dictionaries in residual_momentum
for stock in percentiles.keys():
    # Sum all the values in the first key of the sub-dictionary
    sum_residual_mom = sum(percentiles[stock].values())
    
    # Store the sum in the sums_dict dictionary
    residual_moms_dict[stock] = sum_residual_mom

sorted_mom = dict(sorted(residual_moms_dict.items(),key=lambda item: item[1], reverse=True))

# Print the sums_dict dictionary
print(sorted_mom)

# save to csv
alph_sorted_mom = dict(sorted(residual_moms_dict.items()))
with open('residual_mom.csv', 'w') as f:
    for key in alph_sorted_mom.keys():
        f.write("%s,%s\n"%(key,alph_sorted_mom[key]))

