from ib_insync import IB, Stock

ib = IB()
ib.connect('127.0.0.1', 4002, clientId=1)  # IB Gateway

stock = Stock('AAPL', 'SMART', 'USD')
ib.qualifyContracts(stock)

# Simple example: get last price
ticker = ib.reqMktData(stock, '', False, False)
ib.sleep(2)
print(ticker.last)
