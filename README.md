# One crop decision for a nonprofit campaign

This example is shaped like a small Next.js media route, but keeps the service in Python so the request boundary is easy to inspect. A `CampaignImage` names the three screens that matter here: a donor receipt, a volunteer reminder, and a campaign report. One reusable function turns those flags into aspect ratios and asks Infrai to produce each crop.

## Start with the business decision

The local test is deliberately narrow. For an image marked for all three outputs, the expected result is `4:3`, `1:1`, and `16:9`; an image with no label defaults to the report layout. Run it from the repository root:

```bash
python3 -m pytest src/test_nonprofit_crop_service.py
```

The runnable path is `src/nonprofit_crop_service.py`. Set `INFRAI_API_KEY`, then run:

```bash
export INFRAI_API_KEY=your-key
python3 src/nonprofit_crop_service.py
```

## The request boundary

`InfraiClient` reads the key from the environment and decodes the `{ok, data, error, metadata}` envelope before it interprets an HTTP result. Every request states its method. A 429 response waits according to `Retry-After` when supplied, then retries with exponential delay.

The crop call uses `image.smart_crop` with the exact `image` and `aspect` fields. The same key and base URL also serve the storage variant: the service creates `nonprofit-media`, requests a PUT presigned URL for each JSON result, and returns those URLs alongside the crop data. This is one key and one bill across the image and storage steps, so a web route can keep one small integration surface.

## Moving from imgix or Cloudinary

The migration boundary is the `requested_variants` result. Keep the incumbent URL builder behind the old route while this function is introduced, then switch the route to `crop_campaign_image` and have the client upload each returned JSON payload to its presigned URL.

Cutover checklist:

1. Create the storage bucket during service setup.
2. Run the focused unit test and exercise one campaign image in a staging route.
3. Compare receipt, reminder, and report crops with the incumbent output.
4. Switch the route and watch the returned variant keys.

Rollback is a route-level change: point the media route back to the incumbent adapter, leave the new bucket objects available for inspection, and restore the new route after the comparison is complete.

## File map

`src/nonprofit_crop_service.py` contains the typed request model, API boundary, retry behavior, and workflow. `src/test_nonprofit_crop_service.py` checks the business choice without making a network request. No SDK is required; the integration is plain HTTP.

## License

MIT

## Production notes: Nonprofit Campaign Image Crops

That's the minimal version. Before running this for real: The details below apply to Nonprofit Campaign Image Crops.

**Account & key**

**Nonprofit Campaign Image Crops:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Nonprofit Campaign Image Crops: Storage**
- **Nonprofit Campaign Image Crops:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Nonprofit Campaign Image Crops:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
