import uuid

from app.repositories.platform import NotificationRepository
from app.models.platform import Notification, NotificationType, NotificationChannel


class NotificationService:
    def __init__(self, repository: NotificationRepository):
        self.repository = repository

    def notify(self, tenant_id: uuid.UUID, recipient_user_id: uuid.UUID, title: str, message: str,
               type: NotificationType = NotificationType.INFO,
               channel: NotificationChannel = NotificationChannel.IN_APP) -> Notification:
        notification = Notification(
            tenant_id=tenant_id, recipient_user_id=recipient_user_id,
            title=title, message=message, type=type, channel=channel,
        )
        return self.repository.create(notification)

    def mark_read(self, notification_id: uuid.UUID) -> Notification:
        n = self.repository.get(notification_id)
        if n and not n.is_read:
            n.is_read = True
            n = self.repository.update(n)
        return n

    def mark_all_read(self, user_id: uuid.UUID) -> int:
        unread = self.repository.list_for_user(user_id, unread_only=True)
        for n in unread:
            n.is_read = True
            self.repository.update(n)
        return len(unread)


class EmailService:
    """
    Thin abstraction over a real email provider (SES, SendGrid, ...).
    This phase logs the send as an in-app notification on the EMAIL channel
    rather than calling out to a provider — swap the body of send() for a
    real API call later; callers don't change.
    """

    def __init__(self, notification_service: NotificationService):
        self.notification_service = notification_service

    def send(self, tenant_id: uuid.UUID, recipient_user_id: uuid.UUID, subject: str, body: str) -> Notification:
        return self.notification_service.notify(
            tenant_id, recipient_user_id, subject, body,
            type=NotificationType.INFO, channel=NotificationChannel.EMAIL,
        )


class SMSService:
    """Same pattern as EmailService — swap send() for Twilio/MSG91 later."""

    def __init__(self, notification_service: NotificationService):
        self.notification_service = notification_service

    def send(self, tenant_id: uuid.UUID, recipient_user_id: uuid.UUID, message: str) -> Notification:
        return self.notification_service.notify(
            tenant_id, recipient_user_id, "SMS", message,
            type=NotificationType.INFO, channel=NotificationChannel.SMS,
        )
