"""DI container for the payments bounded context."""

from apps.payments.application.use_cases.payment_operations import (
    IssueSubOrderPartialRefundUseCase,
    ListOrderPaymentsQuery,
    ProcessMockPaymentUseCase,
    RefundOrderPaymentUseCase,
)
from apps.payments.infrastructure.adapters.order_adapter import PaymentOrderAdapter
from apps.payments.infrastructure.persistence.repositories import DjangoPaymentRepository
from shared_kernel.infrastructure.unit_of_work import DjangoUnitOfWork


class PaymentsContainer:
    """Factory wiring infrastructure adapters into payment use cases & queries."""

    @staticmethod
    def process_mock_payment_use_case() -> ProcessMockPaymentUseCase:
        return ProcessMockPaymentUseCase(
            uow=DjangoUnitOfWork(),
            payment_repo=DjangoPaymentRepository(),
            order_port=PaymentOrderAdapter(),
        )

    @staticmethod
    def refund_order_payment_use_case() -> RefundOrderPaymentUseCase:
        return RefundOrderPaymentUseCase(
            uow=DjangoUnitOfWork(),
            payment_repo=DjangoPaymentRepository(),
            order_port=PaymentOrderAdapter(),
        )

    @staticmethod
    def list_order_payments_query() -> ListOrderPaymentsQuery:
        return ListOrderPaymentsQuery(
            payment_repo=DjangoPaymentRepository(),
            order_port=PaymentOrderAdapter(),
        )

    @staticmethod
    def issue_sub_order_partial_refund_use_case() -> IssueSubOrderPartialRefundUseCase:
        return IssueSubOrderPartialRefundUseCase(payment_repo=DjangoPaymentRepository())
