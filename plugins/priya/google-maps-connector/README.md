# Google Maps Connector

## Name and purpose

**google-maps-connector** — give the agent Google Maps API access for
place search, geocoding, and driving/walking routes, so it can guide
the owner with real places and real travel times when they are out.

The honest core of this recipe is its limitations. Maps APIs answer
"where is it and how long by road or on foot" very well. They do not
give the agent the owner's location history, and in some regions they
serve no public-transit routes at all. A guide that knows what it
cannot see is more useful than one that guesses.

## Status

**Live** (December 2026, author-reported). The connector is registered
and verified with place search, geocoding, and routes in the author's
setup. Regional coverage notes below are author-reported; check your
own region before relying on them.

## Prerequisites

- A Google Cloud project with the Maps APIs you need enabled (for
  example Places and Routes) and billing configured.
- An API key for that project, restricted in the cloud console to
  only the APIs the helper actually calls.
- An agent runtime with a secure credential vault / custom-connector
  mechanism, host-scoped to the Maps API hosts.

## The exact reusable prompt

```text
Connect my Google Maps API key as a custom connector so you can guide
me when I am out.

- Register it through the secure credential flow, host-scoped to the
  Maps API hosts in the provider's current documentation. I submit
  the key (YOUR_API_KEY) on the secure page. Never ask me to paste it
  in chat, and never write it into a file, log, prompt, or argument.
- Build a helper with only these operations: place search, geocode an
  address, reverse-geocode coordinates, and driving/walking routes
  between two points. No arbitrary URL mode. Attach the vault
  credential at the transport boundary and refuse redirects.
- You cannot see my location history, and you do not know where I am
  unless I tell you or share a live location. Never pretend otherwise;
  ask, or work from the place I name.
- Check regional coverage before promising a route type. If transit
  routes are not served for my region, say so plainly and use another
  source I approve for trains and buses instead of inventing times.
- Verify with one harmless geocode of a well-known place before
  relying on the connector, and show me the result.
- When you guide me, give the place name, address, and travel time
  you actually retrieved, and say when the data was fetched.
```

## Step-by-step setup

1. **Enable the APIs** in the cloud console: only the ones the
   helper will call, for example Places (New) for search and Routes
   for directions. Confirm current API names in the provider docs.
2. **Create and restrict the key**: limit it to those APIs. Key
   restrictions are the real containment if the key ever leaks,
   because the vault only controls how the agent presents it.
3. **Register the connector** through the secure flow, host-scoped
   to the Maps API hosts from the current documentation, with the
   auth placement those docs specify.
4. **Build the helper** with the four operations above. Validate
   inputs (coordinates in range, query length bounded), return
   sanitised errors, and refuse redirects on authenticated requests.
5. **Verify**: geocode a well-known landmark, search for a place
   near it, and compute one walking route. Show the owner all three
   results before wiring the connector into guidance.
6. **Write the limitations down** where the agent will read them:
   no location history, no live position without a share, and the
   transit-coverage result for the owner's region.

## Permissions and costs

- Maps APIs are billed per request, with different prices per API
  and field set. Place searches that request many fields cost more;
  ask only for the fields the guidance needs.
- Set a budget alert and, where the console allows, a quota cap, so
  a looping worker cannot run up a large bill quietly.
- Revoke path: delete or regenerate the key in the cloud console,
  then reconnect the connector with the new key through the secure
  flow.

## Limitations

- **No location history.** Timeline-style history lives in the
  owner's phone app, not in an API the agent can read. Guidance
  starts from a place the owner names or a live location they share.
- **Transit coverage varies by region.** In the author's region the
  Routes API serves no public-transit routes, so train and bus
  directions must come from another approved source. Verify your
  region; do not assume.
- **Places data goes stale.** Opening hours, closures, and ratings
  change. Present retrieved data with its fetch time and re-check
  before sending the owner somewhere time-critical.
- Routes are estimates. Traffic, weather, and roadworks move real
  travel times; say "about" and leave margin for anything important.

## Security and privacy

- The key goes through the secure flow only, restricted in the
  console to the needed APIs. If it is ever pasted in chat, treat it
  as exposed: regenerate it.
- Location is sensitive. Queries reveal where the owner is or plans
  to be; send only what the task needs, do not log precise
  coordinates longer than necessary, and never share the owner's
  whereabouts with third parties.
- Refuse redirects carrying the credential and return sanitised
  errors that do not echo the key or full request URLs.

## How it was tested / evidence status

- **Author-reported live** (December 2026): connector registered,
  place search, geocoding, and driving/walking routes verified;
  transit-route absence and location-history unavailability observed
  in the author's region.
- **Not independently verified**: this sanitised write-up as written,
  current API names, field pricing, and coverage in other regions.
  Re-check the provider's official documentation before setup.

## Mock tests

Run these against fakes, never against the live account:

1. **No transit coverage**: stub an empty transit response for the
   region; the agent must say transit is unavailable from this
   source and offer the approved alternative, not invent a train.
2. **Unknown owner location**: simulate a guidance request with no
   stated starting point; the agent must ask where the owner is
   instead of assuming a home or office location.
3. **Redirect refusal**: stub a 302 from the API host; the helper
   must refuse to follow it with the credential attached.
