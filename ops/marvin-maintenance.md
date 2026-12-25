# marvin maintenance: weewx

heartofgold reads this before proposing a marvin outage. It informs a proposal; it never authorizes one.
All times are US Eastern. Holds stay on marvin.

1. **Preferred:** 9:00 AM to 5:00 PM on a dry, calm day. **Avoid:** 11:45 PM to 12:15 AM (daily totals close),
   3:00 to 4:30 AM (backups), and any rain, storm or high wind.
2. **Longest planned outage without asking first:** 15 minutes. Weather missed while weewx is down cannot be
   re-fetched. For anything longer, ask: Foundation can take over the radio (`docs/LIFEBOAT-RUNBOOK.md`).
3. **Do not interrupt:** `weewx-db-dump.service` and `weewx-influxdb-backup.service`, both daily at 3:15 AM. Also a
   weewx release or a data correction in progress; those set or announce their own hold.
4. **Recovery check:** `marvinctl --tenant weewx tail /srv/docker/weewx/logs/weewx.log 60` shows new `Added record`
   lines, one minute apart. Allow 10 minutes from boot. `marvinctl --tenant weewx ps` shows `weewx-rtldavis-v2`
   and the InfluxDB container up. Keep the radio stick in its USB port (`5-1`).
5. **Last reviewed:** 2026-12-24 (S237).
