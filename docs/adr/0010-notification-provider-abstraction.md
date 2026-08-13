# ADR-0010 — Notification provider abstraction

**Decision:** in-app, SMTP and push are behind NotificationPort. Foundation assumes Apprise + FCM for push after the spoken “Applizer” reference could not be validated as a push platform. This assumption is explicitly replaceable.
