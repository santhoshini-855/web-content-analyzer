"""Report generator for processed content.

This module provides a simple generator that accepts the analysis dictionary
created by `analyze_content` and an optional list of structured quotes, then
returns a professional-looking report either as JSON (dict) or as a
human-readable string suitable for frontend display or export.

The report includes sections:
 - Overview
 - Sentiment Analysis
 - Key Themes
 - Quotes Extracted

The function is dependency-free and handles missing fields gracefully.
"""
from typing import Any, Dict, List, Optional, Union
import json


def generate_report(analysis: Dict[str, Any], quotes: Optional[List[Dict[str, Any]]] = None, output_format: str = 'json') -> Union[Dict[str, Any], str]:
    """Generate a structured report from analysis and quotes.

    Args:
        analysis: dict returned by `analyze_content`, expected keys include
            'summary' (str), 'keywords' (list), 'sentiment' (str).
        quotes: optional list of structured quotes, each a dict with at least
            a 'text' key and optionally 'author'.
        output_format: 'json' to return a dict (ready for JSON encoding) or
            'text' to return a human-readable string. Default is 'json'.

    Returns:
        A dict (if output_format == 'json') or a formatted string.

    Notes:
        The function tolerates missing analysis fields and empty inputs.
    """
    if analysis is None:
        analysis = {}
    if quotes is None:
        quotes = []

    summary = analysis.get('summary', '') if isinstance(analysis, dict) else ''
    keywords = analysis.get('keywords', []) if isinstance(analysis, dict) else []
    sentiment = analysis.get('sentiment', 'neutral') if isinstance(analysis, dict) else 'neutral'

    # Build structured JSON report
    report = {
        'overview': {
            'summary': summary or '',
            'num_quotes': len(quotes) if quotes is not None else 0,
        },
        'sentiment_analysis': {
            'overall': sentiment,
        },
        'key_themes': {
            'keywords': keywords or []
        },
        'quotes_extracted': quotes or []
    }

    # Enrich sentiment with a short human label
    s_label = (sentiment or '').lower()
    if s_label not in ('positive', 'negative', 'neutral'):
        # fallback if sentiment was a numeric polarity
        try:
            val = float(s_label)
            if val > 0.1:
                report['sentiment_analysis']['overall'] = 'positive'
            elif val < -0.1:
                report['sentiment_analysis']['overall'] = 'negative'
            else:
                report['sentiment_analysis']['overall'] = 'neutral'
        except Exception:
            report['sentiment_analysis']['overall'] = 'neutral'

    # Optionally return a pretty text report
    if output_format == 'text':
        lines: List[str] = []
        lines.append('Overview')
        lines.append('--------')
        if report['overview']['summary']:
            lines.append(report['overview']['summary'])
        else:
            lines.append('(No summary available)')
        lines.append('')

        lines.append('Sentiment Analysis')
        lines.append('------------------')
        lines.append(f"Overall sentiment: {report['sentiment_analysis']['overall']}")
        lines.append('')

        lines.append('Key Themes')
        lines.append('----------')
        if report['key_themes']['keywords']:
            lines.append(', '.join(report['key_themes']['keywords']))
        else:
            lines.append('(No key themes detected)')
        lines.append('')

        lines.append('Quotes Extracted')
        lines.append('----------------')
        if report['quotes_extracted']:
            for i, q in enumerate(report['quotes_extracted'], start=1):
                text = q.get('text', '').strip() if isinstance(q, dict) else str(q)
                author = q.get('author') if isinstance(q, dict) else None
                if author:
                    lines.append(f"{i}. \"{text}\" — {author}")
                else:
                    lines.append(f"{i}. \"{text}\"")
        else:
            lines.append('(No quotes extracted)')

        return '\n'.join(lines)

    # Default: return JSON-ready dict
    return report


if __name__ == '__main__':
    # Quick demo when run directly
    demo_analysis = {'summary': 'Demo summary of content.', 'keywords': ['demo', 'example'], 'sentiment': 'neutral'}
    demo_quotes = [{'text': 'Be yourself; everyone else is already taken.', 'author': 'Oscar Wilde'}]
    print(json.dumps(generate_report(demo_analysis, demo_quotes, output_format='json'), indent=2))