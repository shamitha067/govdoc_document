import logging
from datetime import datetime

logger = logging.getLogger(__name__)


def create_fraud_notification(db, Notification, document_id, fraud_score, doc_type):
    """Create a fraud notification record in the database."""
    try:
        if fraud_score >= 70:
            severity = "HIGH" if fraud_score >= 85 else "MEDIUM"
            message = (
                f"⚠️ Fraud Alert [{severity}]: {doc_type or 'Document'} (ID: {document_id}) "
                f"has a fraud score of {fraud_score:.1f}%. "
                f"This document appears to be tampered or suspicious. Manual verification required."
            )
        else:
            message = (
                f"ℹ️ Notice: {doc_type or 'Document'} (ID: {document_id}) "
                f"has been analyzed with a fraud score of {fraud_score:.1f}%. "
                f"Document appears legitimate."
            )

        notification = Notification(
            document_id=document_id,
            message=message,
            status='unread'
        )
        db.session.add(notification)
        db.session.commit()
        logger.info(f"Notification created for document {document_id}")
        return notification
    except Exception as e:
        logger.error(f"Failed to create notification: {e}")
        db.session.rollback()
        return None


def mark_notification_read(db, Notification, notification_id):
    """Mark a notification as read."""
    try:
        notif = Notification.query.get(notification_id)
        if notif:
            notif.status = 'read'
            db.session.commit()
            return True
        return False
    except Exception as e:
        logger.error(f"Failed to mark notification: {e}")
        return False


def get_unread_count(Notification):
    """Get count of unread notifications."""
    try:
        return Notification.query.filter_by(status='unread').count()
    except Exception as e:
        logger.error(f"Failed to get notification count: {e}")
        return 0
