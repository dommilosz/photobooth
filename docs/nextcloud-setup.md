# Nextcloud upload

Every session goes into its own folder: `photo_01.jpg` … `photo_0N.jpg` and `print.jpg`, the finished design.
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

3. Restart the booth and press **Settings → Network → Test**.

## A QR code for the guests

Guests can take their photos home on the phone. After a session the booth shows a QR code when `guest_url` is set:

```yaml
upload:
  guest_url: https://cloud.example.com/s/XyZ789?dir=/{session}
```

`{session}` stands for the name of the folder with their photos.

Share the folder a second time for this, as **View only**, and put that link here. The first link stays in `share_url`, so that the
booth can send files. Everyone with the QR code can go up one folder and see the photos of the other guests too. Leave
`guest_url` empty if your guests would not like that.

The photos arrive a few seconds after the print starts. Without a network the link works only later.

## Without a network

Each file goes into `data/upload_queue/` first and leaves it once the server has it. Failed uploads
are repeated every `retry_interval_sec` (5 minutes) and after a restart, so an event without Wi-Fi
is fine: connect the booth later and leave it on. **Settings → Network** shows how many files still wait.

## API

```
PUT https://<host>/public.php/dav/files/<token>/photo_01.jpg
Authorization: Basic <token>:<password>
X-Requested-With: XMLHttpRequest
X-NC-Nickname: <session_id>
```

Upload-only shares put the files in a folder named after `X-NC-Nickname`. Other shares ignore that
header, so there the booth creates the folder itself with `MKCOL`.

Session ID = `{event_name}_{YYYYMMDD_HHMMSS}`, for example `Anna_Tom_20270619_213045`. Signs other than letters, digits and `-`
become `_`.
