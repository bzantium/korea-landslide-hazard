# Announcement draft (Phase 4, step announce)

LinkedIn only: the owner stopped announcing on X (2026-12-14), so there is no X draft. The owner
posts it, or approves this exact text for the connector; nothing is posted from here. The blog link
keeps `?ref=linkedin` for the visit counter.

```
A better rain map caught more of Korea's landslides. It still couldn't tell me which hillside would go.

Landslide warnings start from a rain map. Google DeepMind recently opened PARDIG, a global rain dataset that beats NASA's IMERG against radar over Japan. I wanted to know if that edge survives the trip through a landslide model.

So I kept the model fixed, swapped only the rain, and scored both on five years of Korean storms, using public damage records because there is no open landslide map with real positions.

The swap paid off. With the tightest alert budget, the same model caught 64% of the landslide cells with PARDIG, against 46% with IMERG, and it pointed at the right part of each storm.

Then I zoomed in, and the gain ran out. A rain map gives one number for a patch of land kilometres wide; which slope inside it fails depends on the ground, not the rain.

How I built the test from damage records, and the scale where a better map stops helping:
📝 https://bzantium.github.io/posts/korea-landslide-hazard/?ref=linkedin
💻 https://github.com/bzantium/korea-landslide-hazard

#PARDIG #Landslides #EarthObservation #Precipitation #GoogleDeepMind
```

Checks: the first two lines carry the tension without context; one number pair (64% against
46%, post section "The swap catches more"); no method narration beyond one sentence; the repo link
404s until the repo is public, so post only after it goes public or drop that line.
