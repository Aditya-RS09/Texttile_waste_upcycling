"""Orders: buy a lot (opens checkout), list my orders, one order with its timeline.

    POST /api/orders {listingId}   buyer   -> 201 checkout (200 when re-opening your own unpaid order)
    GET  /api/orders               any     -> buyer: bought, seller: sold, admin: all
    GET  /api/orders/{id}          party   -> order + events timeline
Payment itself happens in routers/payments.py.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user, require_role
from app.db.session import get_db
from app.models import OrderStatus, User, UserRole
from app.schemas.order import CheckoutOut, OrderDetailOut, OrderPage, PlaceOrderIn, Prefill
from app.services import orders as order_service
from app.services import payments
from app.services.orders import OrderError

router = APIRouter(prefix="/orders", tags=["orders"])


def _http(exc: OrderError) -> HTTPException:
    return HTTPException(exc.status_code, exc.detail)


@router.post("", response_model=CheckoutOut, status_code=status.HTTP_201_CREATED)
def place_order(
    body: PlaceOrderIn,
    response: Response,
    buyer: User = Depends(require_role(UserRole.buyer)),
    db: Session = Depends(get_db),
) -> CheckoutOut:
    try:
        order, payment, resumed = order_service.place_order(db, buyer, body.listing_id)
    except OrderError as exc:
        raise _http(exc)
    if resumed:
        response.status_code = status.HTTP_200_OK

    order = order_service.get_order_for(db, order.id, buyer)  # reload with everything the output needs
    out = order_service.to_order_out(order)
    return CheckoutOut(
        order=out,
        mode=payments.mode(),
        gateway_order_id=payment.razorpay_order_id,
        key_id=settings.razorpay_key_id if settings.razorpay_enabled else None,
        amount_paise=order.amount_paise,
        reserved_until=out.reserved_until,
        resumed=resumed,
        prefill=Prefill(name=buyer.name, email=buyer.email, contact=buyer.phone),
    )


@router.get("", response_model=OrderPage)
def list_orders(
    status_filter: OrderStatus | None = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50, alias="pageSize"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderPage:
    order_service.release_expired_reservations(db)
    return order_service.list_orders_for(db, user, status_filter, page, page_size)


@router.get("/{order_id}", response_model=OrderDetailOut)
def order_detail(order_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> OrderDetailOut:
    order_service.release_expired_reservations(db)
    try:
        return order_service.to_order_detail(order_service.get_order_for(db, order_id, user))
    except OrderError as exc:
        raise _http(exc)
