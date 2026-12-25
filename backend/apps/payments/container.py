"""DI container for the payments bounded context."""

from django.conf import settings

from apps.payments.application.money_back import GatewayMoneyBack
from apps.payments.application.use_cases.gateway_checkout import (
    RecordGatewayPaymentUseCase,
    SendGatewayRefundUseCase,
    StartGatewayCheckoutUseCase,
)
from apps.payments.application.use_cases.payment_operations import (
    IssueSubOrderPartialRefundUseCase,
    ListOrderPaymentsQuery,
    ProcessMockPaymentUseCase,
    RefundOrderPaymentUseCase,
)
from apps.payments.domain.exceptions import PaymentMethodDisabledError
from apps.payments.domain.value_objects import PaymentProvider
from apps.payments.infrastructure.adapters.order_adapter import PaymentOrderAdapter
from apps.payments.infrastructure.gateways.stripe import StripeCheckoutGateway
from apps.payments.infrastructure.persistence.repositories import (
    DjangoGatewayRefundRepository,
    DjangoPaymentRepository,
)
from apps.payments.infrastructure.tasks import CeleryRefundQueue
from shared_kernel.infrastructure.unit_of_work import DjangoUnitOfWork


class PaymentsContainer:
    """Factory wiring infrastructure adapters into payment use cases & queries."""

    @staticmethod
    def payment_provider() -> PaymentProvider:
        return PaymentProvider(settings.PAYMENT_PROVIDER)

    @staticmethod
    def _stripe_gateway() -> StripeCheckoutGateway:
        return StripeCheckoutGateway(
            secret_key=settings.STRIPE_SECRET_KEY,
            webhook_secret=settings.STRIPE_WEBHOOK_SECRET,
            api_base=settings.STRIPE_API_BASE,
            frontend_base_url=settings.FRONTEND_BASE_URL,
        )

    @staticmethod
    def _enabled_gateway() -> StripeCheckoutGateway:
        if PaymentsContainer.payment_provider() != PaymentProvider.STRIPE:
            raise PaymentMethodDisabledError()
        return PaymentsContainer._stripe_gateway()

    @staticmethod
    def _money_back() -> GatewayMoneyBack:
        return GatewayMoneyBack(
            refund_repo=DjangoGatewayRefundRepository(), queue=CeleryRefundQueue()
        )

    @staticmethod
    def start_gateway_checkout_use_case() -> StartGatewayCheckoutUseCase:
        return StartGatewayCheckoutUseCase(
            order_port=PaymentOrderAdapter(), gateway=PaymentsContainer._enabled_gateway()
        )

    @staticmethod
    def record_gateway_payment_use_case() -> RecordGatewayPaymentUseCase:
        return RecordGatewayPaymentUseCase(
            uow=DjangoUnitOfWork(),
            payment_repo=DjangoPaymentRepository(),
            order_port=PaymentOrderAdapter(),
            gateway=PaymentsContainer._enabled_gateway(),
            money_back=PaymentsContainer._money_back(),
        )

    @staticmethod
    def send_gateway_refund_use_case() -> SendGatewayRefundUseCase:
        return SendGatewayRefundUseCase(
            refund_repo=DjangoGatewayRefundRepository(),
            gateway=PaymentsContainer._stripe_gateway(),
            queue=CeleryRefundQueue(),
        )

    @staticmethod
    def process_mock_payment_use_case() -> ProcessMockPaymentUseCase:
        # Buyers choose the result of a simulated payment, so it must be off with a real provider
        if PaymentsContainer.payment_provider() != PaymentProvider.MOCK:
            raise PaymentMethodDisabledError()
        return PaymentsContainer.demo_payment_use_case()

    @staticmethod
    def demo_payment_use_case() -> ProcessMockPaymentUseCase:
        """Simulated payments for the demo seeder, whichever provider buyers use."""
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
            money_back=PaymentsContainer._money_back(),
        )

    @staticmethod
    def list_order_payments_query() -> ListOrderPaymentsQuery:
        return ListOrderPaymentsQuery(
            payment_repo=DjangoPaymentRepository(),
            order_port=PaymentOrderAdapter(),
        )

    @staticmethod
    def issue_sub_order_partial_refund_use_case() -> IssueSubOrderPartialRefundUseCase:
        return IssueSubOrderPartialRefundUseCase(
            payment_repo=DjangoPaymentRepository(),
            money_back=PaymentsContainer._money_back(),
        )
