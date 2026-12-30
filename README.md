# Birdfy for Home Assistant

An unofficial, independently maintained fork of
[dakahler/homeassistant-birdfy](https://github.com/dakahler/homeassistant-birdfy).
Thanks to the original project for Highlights and Monthly Recap support. This
fork adds authenticated Moments, new-arrival events, feeder sensors, and a
bundled Lovelace card. See [our releases](https://github.com/BeardedTinker/homeassistant-birdfy/releases/latest)
for the latest stable version.

## Features

- Discovers recognized Birdfy feeders from a Birdfy account.
- Polls each feeder's Moments feed every five minutes.
- Fires `birdfy_new_moment` once for each newly detected arrival.
- Exposes compact daily counters, the latest species, and the latest image.
- Bundles an English/Croatian Moments card with image and video playback.
- Retains Highlight and monthly Recap support through optional share UUIDs.

The full feed and temporary signed media URLs are not stored in sensor
attributes. The card requests at most 20 Moments when it is opened and caches
the response in memory for 60 seconds.

## Installation

**Already using Birdfy?** Read [Switching from the original integration](#switching-from-the-original-integration)
before installing. The Birdfy entry in the default Marketplace catalog is the
original project. This fork is currently available as a custom repository.

### Marketplace (Home Assistant 2026.11 and newer)

[![Open Birdfy in your Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=BeardedTinker&repository=homeassistant-birdfy&category=integration)

1. As an administrator, open **Settings → Marketplace** and choose **Add from link**.
2. Enter `https://github.com/BeardedTinker/homeassistant-birdfy` and select
   **Integration** if prompted. Connect GitHub if Marketplace asks.
3. Install **Birdfy** from `BeardedTinker/homeassistant-birdfy`. Restart Home
   Assistant if prompted.
4. Open **Settings → Devices & services → Add integration** and select **Birdfy**.

### HACS (Home Assistant 2026.10 and older)

1. Open HACS and choose **Custom repositories** from the menu.
2. Add `https://github.com/BeardedTinker/homeassistant-birdfy` as an
   **Integration**.
3. Download **Birdfy** from `BeardedTinker/homeassistant-birdfy`.
4. Restart Home Assistant.
5. Open **Settings → Devices & services → Add integration** and select **Birdfy**.

### Manual installation

For a new installation, download the source archive from
[our latest release](https://github.com/BeardedTinker/homeassistant-birdfy/releases/latest).
Copy its `custom_components/birdfy` folder into your Home Assistant
configuration's `custom_components` directory, restart Home Assistant, and add
**Birdfy** under **Settings → Devices & services**. Manual installations do not
receive update notifications from this repository through Marketplace.

### Switching from the original integration

Both repositories use the same Home Assistant domain (`birdfy`) and install into
`custom_components/birdfy`. **Do not install both repositories.** If the original
is already installed through Marketplace, adding this fork as a custom repository
does not switch where your updates come from.

Marketplace [does not currently support switching the installed repository
while keeping the integration configured](https://github.com/home-assistant/core/issues/197217).
If keeping your existing configuration and entities matters, leave the original
installation in place for now. Do not delete the Birdfy configuration from
**Devices & services** just to switch sources. The steps above are for fresh
installations; this project does not yet provide a tested Marketplace migration.

## Configuration

At least one of these configuration methods is required:

- **Birdfy account email and password** enable authenticated Moments, feeder
  discovery, new-arrival events, compact Moments entities, and the card.
- **Highlight UUID** enables the legacy shared Highlights sensors.
- **Monthly Recap share link** enables the official monthly Recap sensors. Paste the full share URL or its UUID.

The account password is converted to the digest required by Birdfy before it is
stored. Renewable authentication tokens are refreshed and persisted by the
integration.

### Finding share UUIDs

**Monthly Recap links must be replaced each month if you want the latest report.**
Birdfy makes a share link for one report. Home Assistant refreshes that report
but does not find the next month's link automatically.

1. In the Birdfy app, open the report you want and tap **Share**.
2. In Home Assistant, go to **Settings → Devices & services → Birdfy → Configure**.
3. Paste the new link into **Monthly Recap share link** and save.

If Home Assistant is still showing an older report after the first seven days
of a new month, check **Settings → System → Repairs** for a Birdfy reminder. The
reminder shows the date of the current report; it does not mean that Birdfy has
already published a newer one. It clears when the reported month catches up or
you clear the Recap field. You can also ignore the reminder if you want to keep
an older report.

For **Highlights**, copy the value after `uuid=` from its share URL. You can also
enter only the UUID for a Monthly Recap link:

```text
https://highlight.birdfy.com/?uuid=YOUR_UUID
https://recap.birdfy.com/?uuid=YOUR_UUID
```

Account login and share UUIDs can be used together.

## Moments entities

Each authenticated feeder creates:

- **Moments Today**
- **Bird Visits Today**
- **Moment Species Today**
- **Last Moment Species**
- **Last Moment** image

Entity attributes contain only bounded metadata. The latest image is served
through Home Assistant's image proxy.

## Bundled dashboard card

The integration registers `custom:birdfy-moments-card` automatically when
Lovelace uses storage-managed resources. Add it with the visual card editor and
select a Birdfy feeder.

Example YAML:

```yaml
type: custom:birdfy-moments-card
device_id: YOUR_HOME_ASSISTANT_DEVICE_ID
title: Garden Birdfy
limit: 20
moments_entity: sensor.garden_birdfy_moments_today
visits_entity: sensor.garden_birdfy_bird_visits_today
species_count_entity: sensor.garden_birdfy_moment_species_today
latest_species_entity: sensor.garden_birdfy_last_moment_species
latest_image_entity: image.garden_birdfy_last_moment
```

For YAML-managed Lovelace resources, add this module manually:

```yaml
url: /birdfy/birdfy-moments-card.js?v=1.2.3
type: module
```

The optional summary entities let the closed card show current counts, species,
and the Home Assistant image-proxy URL. The card requests the full feed and
temporary Birdfy media URLs only when the modal is opened. It does not use
entity-state feed attributes, `localStorage`, or `sessionStorage`.

## New Moment event

The integration fires `birdfy_new_moment` with:

- `serial_number`
- `device_name`
- `alarm_id`
- `species`
- `ai_labels`
- `detection_time`
- `image_url`
- `video_url`

Example notification automation:

```yaml
alias: Birdfy - Notify on new Moment
triggers:
  - trigger: event
    event_type: birdfy_new_moment
actions:
  - action: notify.mobile_app_your_phone
    data:
      title: "Birdfy: {{ trigger.event.data.species }}"
      message: >
        New Moment at {{ trigger.event.data.device_name }}
        ({{ trigger.event.data.detection_time }}).
      data:
        image: "{{ trigger.event.data.image_url }}"
mode: queued
max: 10
```

Media URLs in the event are temporary Birdfy URLs intended for immediate
automation use.

## Update intervals

- Authenticated Moments: 5 minutes
- Shared Highlights: 15 minutes
- Monthly Recap: 60 minutes

## Support

Report issues at
<https://github.com/BeardedTinker/homeassistant-birdfy/issues>.

This project is unofficial and is not affiliated with Birdfy or Netvue.

## License

MIT
