"""
Notification system for sending booking confirmations and trip updates.
"""

from core.notifications.email_service import EmailService
from core.notifications.notification_manager import NotificationManager

__all__ = ["EmailService", "NotificationManager"]
