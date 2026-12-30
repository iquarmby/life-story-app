# Music rights and asset delivery

Product requirement: the finished programme should contain actual selected recordings, subject to lawful supply and explicit permission. Treat this as a separate business/rights dependency, not an API feature or assumptions about fair use. This is a UK-first planning document, not legal advice. Do not build fetching, scraping, ripping or reconstruction of protected music from external sources. For the POC use an original synthetic test tone, silent placeholders, or user-supplied recordings explicitly authorised for the intended use.

## Rights matrix
For each selected recording verify both musical composition/publishing rights and recording/master rights. Obtain written confirmation covering personalised programmes, copying/storage, incorporating recording in edited spoken programme, any shortening/fades/music under speech, private on-demand streaming, downloads, sharing, territories, term, usage reporting, and whether AI-related processing/transcription is permitted (not needed for selected music). Private audience or paid streaming subscription does not itself establish permission. Playback links are separate from embedding audio. Artwork/artist images and branding may require separate rights. Never mimic the BBC show's protected theme/presenter.

UK starting points:
- PPL Linear Webcast Licence exclusions include interactive/on-demand and download uses: https://www.ppluk.com/help-centre/faq/what-rights-are-not-granted-under-a-linear-webcast-licence/
- PPL music services explains that consumer on-demand recording rights are typically directly licensed: https://www.ppluk.com/licensing/music-services-and-dubbing/
- PRS Limited Online Music Licence guide may cover certain small UK online services for composition rights but explicitly excludes recording rights: https://www.prsformusic.com/-/media/files/prs-for-music/licensing/online-licensing/loml-guide.pdf
Checked 30 Dec 2026; precise terms/scope and tariffs require provider confirmation. PPL/PRS are initial contacts, not a guarantee that blanket licences exist for this product. Seek advice from a qualified music licensing specialist before commercial launch.

## Questions for rights holders/collecting societies
- Is personalised, private radio-style audio mixing of complete selected commercial masters with user interviews covered? Which specific composition and master rights are needed?
- Are full songs and edited excerpts permitted, including fades and interruptions? Can users store a personal programme, stream it on demand, download it indefinitely, or share a revocable link with family?
- Can the service serve UK only, how is territory determined, and what if a programme includes tracks unavailable outside UK?
- How must masters be supplied, how is catalogue availability validated, what reporting identifiers/usage and security are needed?
- What charges/minimum guarantees, restrictions, expiry, removals and deletion procedures apply? What about previously downloaded files?
- Is the intended free-to-user commercial service covered, even if funded by sponsors or gifts later?

## Engineering contract
RightsGrant fields: asset_id, recording identifier (ISRC when available), composition ref (ISWC if available), version/performer, master and composition proof references, agreement/contact, territory list, valid_from/until, allowed clip lengths/offsets, flags {ingest, store, incorporate, edit, stream_private, download, share}, reporting requirements, status pending/verified/revoked/expired. Proof material stays in protected operator store; simple Boolean in user form is not verification for commercial catalogue.

Separate MetadataCatalogue (title, artist, recording version, ID, availability); AuthorisedAssetStore (ingest approved supplied asset, checksum); RightsService (check uses, current date, territory, guest consent, version, grant). No raw file URLs exposed to AI. A model may only refer to eligible IDs. Validate rights before ingest, EDL proposal, render and every stream/download/share, including revision/expiry. If unknown, deny music; offer speech-only alternative and retain song metadata. Invalidate derived renders with revoked/expired rights; show user friendly unavailable notice. Rights for stream do not imply export. Programme inherits intersection of all segment permissions; approved delivery checks both privacy and rights. Previously delivered files cannot be reliably recalled.

## Release gate
Written clearance, authorised supply/catalogue, territory policy, expiry monitoring, accounting/reporting, licensed asset protection, financial viability, and legal review. If any unavailable, ship only speech-only programme or cleared material; do not label commercial music as licensed. No commercial assets in repository or test fixtures.
