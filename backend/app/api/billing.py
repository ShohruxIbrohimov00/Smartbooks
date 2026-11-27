"""Tariflar va obuna. To'lov integratsiyasi (Click/Payme) keyingi bosqichda;
hozircha admin to'lovni qo'lda tasdiqlaydi."""

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user, require_admin
from app.core.timeutil import local_today
from app.models import Payment, Subscription, Tariff, User
from app.schemas import ActivateIn, SubscriptionOut, TariffOut

router = APIRouter(prefix="/api", tags=["billing"])


@router.get("/tariffs", response_model=list[TariffOut])
def tariffs(db: Session = Depends(get_db)):
    return db.scalars(select(Tariff).where(Tariff.is_active).order_by(Tariff.price_monthly)).all()


@router.get("/subscriptions/me", response_model=SubscriptionOut | None)
def my_subscription(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    today = local_today()
    return db.scalar(
        select(Subscription)
        .where(Subscription.user_id == user.id, Subscription.status == "active", Subscription.end_date >= today)
        .order_by(Subscription.end_date.desc())
    )


@router.post("/admin/subscriptions/activate", response_model=SubscriptionOut)
def activate(data: ActivateIn, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    user = db.scalar(select(User).where(User.phone == data.user_phone))
    tariff = db.scalar(select(Tariff).where(Tariff.code == data.tariff_code, Tariff.is_active))
    if user is None or tariff is None:
        raise HTTPException(404, "Foydalanuvchi yoki tarif topilmadi")
    today = local_today()
    current = db.scalar(
        select(Subscription)
        .where(Subscription.user_id == user.id, Subscription.status == "active", Subscription.end_date >= today)
        .order_by(Subscription.end_date.desc())
    )
    # Faol obuna bo'lsa, uning oxiridan uzaytiramiz
    start = current.end_date + timedelta(days=1) if current else today
    sub = Subscription(
        user_id=user.id,
        tariff_id=tariff.id,
        start_date=start,
        end_date=start + timedelta(days=30 * data.months) - timedelta(days=1),
        status="active",
    )
    db.add(sub)
    db.flush()
    db.add(
        Payment(
            user_id=user.id,
            subscription_id=sub.id,
            amount=data.amount_paid if data.amount_paid is not None else tariff.price_monthly * data.months,
            provider="manual",
            status="paid",
        )
    )
    db.commit()
    db.refresh(sub)
    return sub
