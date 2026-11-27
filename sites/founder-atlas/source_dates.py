"""Publication dates keep the publisher's calendar day and their evidence basis.

Modification, retrieval and financial measurement dates are never fallbacks.
"""
import re
from datetime import date, datetime


def calendar_day(value):
    if not isinstance(value, str) or not re.match(r'^\d{4}-\d{2}-\d{2}(?:T|$)', value):
        return None
    try:
        day = date.fromisoformat(value[:10]).isoformat()
        if len(value) > 10:
            datetime.fromisoformat(value.replace('Z', '+00:00'))
        return day
    except ValueError:
        return None


def publication_fields(record, audit=None, video=False):
    audit = audit or {}
    value = (audit.get('published_at') if audit.get('status') == 'verified_source_metadata' else None) if video else record.get('published_at')
    day = calendar_day(value)
    status = audit.get('status') or ('publisher_metadata_only' if day else 'not_collected')
    if not day and value:
        status = 'invalid_source_date'
    return {
        'published_at': day,
        'publication_date_raw': audit.get('publish_timestamp') or value,
        'upload_timestamp': audit.get('upload_timestamp'),
        'publication_date_evidence': audit.get('evidence') or audit.get('provenance', []),
        'publication_date_status': status,
        'publication_date_basis': audit.get('basis') or (
            'Starter Story article:published_time metadata; visible date not corroborated'
            if day and not video else 'YouTube publication metadata not yet collected'),
        'publication_date_conflicts': audit.get('conflicts', []),
        'modified_at': calendar_day(record.get('modified_at')),
        'retrieved_at': record.get('retrieved_at') or audit.get('retrieved_at'),
    }


def latest_source_publication(sources):
    dated = [s for s in sources if calendar_day(s.get('published_at'))]
    if not dated:
        return None
    source = max(dated, key=lambda s: calendar_day(s['published_at']))
    return {k: source.get(k) for k in (
        'published_at', 'publication_date_status', 'publication_date_basis',
        'publication_date_conflicts')} | {'source_url': source['url']}
