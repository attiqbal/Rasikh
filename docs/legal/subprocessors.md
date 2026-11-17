# Subprocessors

The outside providers that process data for us. We update this list before adding a provider and notify Guardians 30 days ahead.

| Purpose | Provider | Data they process | Location | Status |
| --- | --- | --- | --- | --- |
| Hosting and database | Oracle Cloud Infrastructure | All service data, encrypted | London, UK | In use |
| Email delivery | Resend (sending); Cloudflare (receiving support mail) | Email address, message content | USA / global | In use |
| Payments | Stripe (Managed Payments) | Guardian email, billing details (we do not see card numbers), package bought | UK / EU / USA | In use |
| AI tutor (optional) | Anthropic | Tutor question text and approved question content, no identifiers | USA | In use; off unless a guardian turns it on |
| Error monitoring | None | None | n/a | Not used |
| Calculator | Desmos | Not enabled. The built-in calculator is used instead; it runs in your browser and sends nothing | Browser | Not enabled |
