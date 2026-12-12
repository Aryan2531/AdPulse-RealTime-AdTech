# AdPulse Event Schema

## Bid Request
- request_id: string
- user_id: string
- app_or_site: string
- ad_slot: string
- city: string
- device: string
- os: string
- floor_price: float
- timestamp: UTC timestamp

## Ad Event
- event_id: string
- request_id: string
- campaign_id: string
- event: win/impression/click/install
- price_paid: float
- timestamp: UTC timestamp

## Campaign Metrics
- campaign_id: string
- window_start: UTC timestamp
- impressions: integer
- clicks: integer
- spend: float
- ctr: float
