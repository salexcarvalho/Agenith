# Notifications

## Channels

- in-app;
- SMTP email;
- mobile push.

## Architecture

```text
Domain event/use case
   -> NotificationService
   -> NotificationPort
      -> InAppAdapter
      -> SMTPAdapter
      -> PushAdapter
```

The foundation assumes **Apprise** for a Python-friendly notification adapter and FCM for mobile push delivery, because the originally spoken name “Applizer” could not be matched to a recognized push platform during architecture validation. Keep the provider behind `NotificationPort` so this assumption is replaceable.

## Device registration

Store:
- user;
- device/app installation ID;
- platform;
- push token;
- locale;
- last seen;
- enabled/revoked status.

Never expose another user's device token.

## Initial notification events

- invitation proposed/approved/rejected;
- invitation accepted;
- task assigned/mentioned;
- approval requested/decided;
- agent run waiting for human;
- important project notification;
- security/account email.

## Reliability

Delivery attempts must have retry/error state. Notification failure must not roll back the underlying authoritative business transaction unless explicitly required.
