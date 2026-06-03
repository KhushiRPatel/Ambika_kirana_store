"""
Notification utilities — Email (Brevo SMTP) + SMS (Twilio).

Email : set EMAIL_HOST_USER + EMAIL_HOST_PASSWORD in .env  (Brevo free 300/day)
SMS   : set TWILIO_ACCOUNT_SID + TWILIO_AUTH_TOKEN + TWILIO_FROM_NUMBER in .env
Both can be active at the same time. Either can be left blank to disable.
"""

import re
import logging
from django.core.mail import send_mail
from django.conf import settings

logger = logging.getLogger(__name__)


def _normalize_phone(phone: str) -> str:
    """Return E.164 Indian number (+91XXXXXXXXXX) or empty string if invalid."""
    digits = re.sub(r'\D', '', phone.strip())
    if digits.startswith('91') and len(digits) == 12:
        digits = digits[2:]
    elif digits.startswith('0') and len(digits) == 11:
        digits = digits[1:]
    if len(digits) != 10:
        return ''
    return f'+91{digits}'


def _send_sms(phone: str, message: str) -> bool:
    """Send SMS via Twilio (https://www.twilio.com — free $15 trial)."""
    sid   = getattr(settings, 'TWILIO_ACCOUNT_SID', '')
    token = getattr(settings, 'TWILIO_AUTH_TOKEN', '')
    from_number = getattr(settings, 'TWILIO_FROM_NUMBER', '')
    if not (sid and token and from_number):
        return False

    to_number = _normalize_phone(phone)
    if not to_number:
        logger.warning('SMS skipped — invalid phone: %s', phone)
        return False

    try:
        from twilio.rest import Client
        client = Client(sid, token)
        msg = client.messages.create(
            body=message,
            from_=from_number,
            to=to_number,
        )
        logger.info('SMS sent: %s → %s', msg.sid, to_number)
        return True
    except Exception as exc:
        logger.error('Twilio SMS failed: %s', exc)
        return False



def notify_order_placed(order):
    """Notify customer when order is placed."""
    user = order.user
    items_text = '\n'.join(
        f'  - {item.product.name} x{item.quantity}  \u20b9{item.get_subtotal()}'
        for item in order.items.select_related('product')
    )
    subject = f'Order #{order.id} Confirmed \u2014 Ambika Kirana Store'
    body = (
        f'Hi {user.first_name or user.username},\n\n'
        f'Thank you for your order!\n\n'
        f'Order ID  : #{order.id}\n'
        f'Items     :\n{items_text}\n\n'
        f'Total     : \u20b9{order.total_price}\n'
        f'Deliver to: {order.shipping_address}, {order.shipping_city}\n\n'
        f'We will notify you when your order is approved and shipped.\n\n'
        f'\u2014 Ambika Kirana Store'
    )
    sms_body = (
        f'Order #{order.id} confirmed! Total: Rs.{order.total_price}. '
        f'We will update you on dispatch. - Ambika Kirana Store'
    )

    if user.email:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL,
                  [user.email], fail_silently=True)

    if order.phone_number:
        _send_sms(order.phone_number, sms_body)


def notify_order_status(order, owner_note=''):
    """Notify customer when owner changes order status."""
    user = order.user
    status_label = order.get_status_display().upper()
    note_line = f'\nStore note: {owner_note}' if owner_note else ''
    subject = f'Order #{order.id} is now {status_label} \u2014 Ambika Kirana Store'
    body = (
        f'Hi {user.first_name or user.username},\n\n'
        f'Your order #{order.id} status: {status_label}.{note_line}\n\n'
        f'Total: \u20b9{order.total_price}\n'
        f'Track your order: http://127.0.0.1:8000/orders/{order.id}/\n\n'
        f'\u2014 Ambika Kirana Store'
    )
    sms_body = (
        f'Order #{order.id} update: {status_label}.{note_line} - Ambika Kirana Store'
    )

    if user.email:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL,
                  [user.email], fail_silently=True)

    if order.phone_number:
        _send_sms(order.phone_number, sms_body)


def notify_return_updated(return_req):
    """Notify customer when owner updates a return request."""
    user = return_req.order.user
    status_label = return_req.status.capitalize()
    note_line = f'\nStore note: {return_req.owner_note}' if return_req.owner_note else ''
    subject = f'Return Request #{return_req.id} {status_label} \u2014 Ambika Kirana Store'
    body = (
        f'Hi {user.first_name or user.username},\n\n'
        f'Your return request for Order #{return_req.order.id} has been {status_label}.{note_line}\n\n'
        f'If you have questions, contact us at the store.\n\n'
        f'\u2014 Ambika Kirana Store'
    )
    sms_body = (
        f'Return request #{return_req.id} for Order #{return_req.order.id}: '
        f'{status_label}.{note_line} - Ambika Kirana Store'
    )

    if user.email:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL,
                  [user.email], fail_silently=True)

    if return_req.order.phone_number:
        _send_sms(return_req.order.phone_number, sms_body)
