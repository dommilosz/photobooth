# Nextcloud upload

Every session goes into its own folder: `photo_01.jpg` … `photo_0N.jpg` and `sheet.jpg`.
Checked against Nextcloud 32.

## Share setup

1. Create a folder and share it by link. All three kinds work:

   | Kind of share | Who can see the photos through the link |
   | --- | --- |
   | **File drop** (upload only) or **file request** | nobody, only the owner of the folder |
   | **Allow upload and editing** | everyone with the link, who can also delete them |

   Pick the first if the link could get into other hands, for example with the memory card.

2. Put the link in `config/local.yaml`, with the password if the share has one:

   ```yaml
   upload:
     enabled: true
     share_url: https://cloud.example.com/s/AbCdEf123
     password: ''
   ```

3. Restart the booth and press **Test Nextcloud upload** in Settings.

## Without a network

Each file goes into `data/upload_queue/` first and leaves it once the server has it. Failed uploads
are repeated every `retry_interval_sec` (5 minutes) and after a restart, so an event without Wi-Fi
is fine: connect the booth later and leave it on.

## API

```
PUT https://<host>/public.php/dav/files/<token>/photo_01.jpg
Authorization: Basic <token>:<password>
X-Requested-With: XMLHttpRequest
X-NC-Nickname: <session_id>
```

Upload-only shares put the files in a folder named after `X-NC-Nickname`. Other shares ignore that
header, so there the booth creates the folder itself with `MKCOL`.

Session ID = `{event_name}_{YYYYMMDD_HHMMSS}`.
