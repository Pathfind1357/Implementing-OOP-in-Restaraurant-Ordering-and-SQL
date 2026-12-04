class Payment:
    method = None  # saved to the payment.method column (names match the dummy data)

    def __init__(self, amount):
        self.amount = amount


class CashPayment(Payment):
    method = "Cash"


class QRISPayment(Payment):
    method = "QRIS"


class EWalletPayment(Payment):
    method = "E-Wallet"


class TransferPayment(Payment):
    method = "Bank Transfer"


class CardPayment(Payment):
    method = "Debit Card"
