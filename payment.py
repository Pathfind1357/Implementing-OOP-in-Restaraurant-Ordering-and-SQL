# models/payment.py
class Payment:
    method = None  # disimpan ke kolom payment.method

    def __init__(self, amount):
        self.amount = amount

class CashPayment(Payment):
    method = "cash"

class EWalletPayment(Payment):
    method = "ewallet"

class TransferPayment(Payment):
    method = "transfer"
