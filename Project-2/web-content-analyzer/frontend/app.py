import streamlit as st
import requests
import sys
import os
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

# Make backend src importable by adding backend/src to sys.path
BACKEND_SRC = Path(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))


# Attempt to import backend modules
ScraperService = None
ScrapedContent = None
ContentExtractor = None
ai_analyze = None
AIService = None
import_errors = {}

try:
	from scrapers.web_scraper import WebScraperService, ScrapedContent
	ScraperService = WebScraperService
except Exception as e:
	import_errors['scraper'] = str(e)

try:
	from processors.content_extraction import ContentExtractor
except Exception as e:
	import_errors['processor'] = str(e)

try:
	# backend ai module may be at services or ai.service; try common locations
	try:
		from services.ai_service import AIService
		AIService = AIService
	except Exception:
		try:
			from ai.service import analyze_content as ai_analyze
		except Exception as e:
			import_errors['ai'] = str(e)
			ai_analyze = None
		AIService = None
except Exception as e:
	import_errors['ai'] = str(e)


def scrape_url_wrapper(url: str, timeout: int = 10) -> dict:
	"""Return dict {'url', 'html'} by using local ScraperService if available, otherwise call backend /extract."""
	# Local scraper
	if ScraperService:
		try:
			svc = ScraperService()
			res = svc.scrape_url(url, timeout=timeout)
			if res:
				return {'url': res.url, 'html': res.html}
			raise RuntimeError('local scrape returned no content')
		except Exception as e:
			raise

	# Fallback to backend /extract which returns title/text/metadata
	try:
		resp = requests.post(f"{backend_url.rstrip('/')}/extract", json={"url": url}, timeout=10)
		resp.raise_for_status()
		data = resp.json()
		if not data:
			raise RuntimeError('backend returned no data')
		if data.get('error'):
			raise RuntimeError(data.get('error'))
		return {'url': url, 'html': data.get('text', '')}
	except Exception:
		raise


def extract_content_wrapper(html: str) -> dict:
	"""Return dict {'title','text','metadata'} using local ContentExtractor if available, otherwise attempt to parse minimal title/text."""
	if ContentExtractor:
		try:
			extractor = ContentExtractor()
			extracted = extractor.extract(html)
			if extracted:
				return {'title': extracted.title, 'text': extracted.text, 'metadata': extracted.metadata}
			return {'title': '', 'text': '', 'metadata': {}}
		except Exception:
			raise
	# Minimal fallback: very small heuristic using BeautifulSoup if available via requests dependency
	try:
		from bs4 import BeautifulSoup
		soup = BeautifulSoup(html, 'html.parser')
		title_tag = soup.find('title')
		title = title_tag.text.strip() if title_tag else ''
		body = soup.find('body')
		text = body.get_text(separator='\n').strip() if body else ''
		return {'title': title, 'text': text, 'metadata': {}}
	except Exception:
		raise


def analyze_text_wrapper(text: str, url: str = None, competitors: list = None) -> dict:
	"""Return analysis dict using local ai_analyze if available, otherwise call backend /extract for basic data or return None."""
	if ai_analyze:
		try:
			res = ai_analyze(text, url=url, competitors=competitors or [])
			# If Pydantic model returned, convert to dict
			try:
				return res.dict()
			except Exception:
				return res
		except Exception:
			raise

	# No local AI -> attempt backend analyze endpoint if exists (reuse /extract as fallback)
	try:
		resp = requests.post(f"{backend_url.rstrip('/')}/extract", json={"url": url}, timeout=10)
		resp.raise_for_status()
		data = resp.json()
		# No AI fields but return available parts
		if not data:
			return {'error': 'backend returned no data'}
		return {'title': data.get('title'), 'text': data.get('text'), 'metadata': data.get('metadata')}
	except Exception:
		return {'error': str(Exception)}


def is_valid_url(url: str) -> bool:
	"""Basic URL validation: must have http/https scheme and netloc."""
	if not url or not isinstance(url, str):
		return False
	try:
		parts = urlparse(url)
		return parts.scheme in ('http', 'https') and bool(parts.netloc)
	except Exception:
		return False

def ping_backend(url: str = "http://localhost:8000/health") -> dict:
	try:
		r = requests.get(url, timeout=2)
		return {"status_code": r.status_code, "text": r.text[:200]}
	except Exception as e:
		return {"error": str(e)}


def display_results(data):
	"""Render extraction/analysis results in the Streamlit UI.

	Sections:
	- 🧾 Metadata
	- 📝 Extracted Text or Quotes (bullet points)
	- 🧠 AI Analysis (summary, sentiment, keywords)

	Handles missing fields gracefully.
	"""
	if not data:
		st.info('No results to display')
		return

	if isinstance(data, str):
		st.header('Result')
		st.write(data)
		return

	# Top-level error handling
	if isinstance(data, dict) and data.get('error'):
		st.error(f"Backend error: {data['error']}")
		return

	with st.container():
		st.markdown('## 🔎 Extraction & Analysis Results')

		# Title / URL
		title = None
		if isinstance(data, dict):
			title = data.get('title') or data.get('url') or data.get('source')
		if title:
			st.markdown(f"### 🏷️ Title")
			st.write(title)

		# Metadata
		metadata = None
		if isinstance(data, dict):
			metadata = data.get('metadata') or data.get('meta')
		st.markdown('### 🧾 Metadata')
		if metadata:
			try:
				st.json(metadata)
			except Exception:
				st.write(metadata)
		else:
			st.write('_(no metadata available)')

		# Extracted Text or Quotes
		st.markdown('### 📝 Extracted Text / Quotes')
		quotes = None
		text_val = None
		if isinstance(data, dict):
			quotes = data.get('quotes')
			# support older payloads
			if not quotes:
				quotes = data.get('extracted_quotes')
			text_val = data.get('text') or data.get('content')

		if quotes and isinstance(quotes, list):
			if len(quotes) == 0:
				st.write('_(no quotes extracted)')
			else:
				# Render as bulleted list with optional author
				md_lines = []
				for q in quotes:
					try:
						txt = q.get('text') if isinstance(q, dict) else str(q)
						author = q.get('author') if isinstance(q, dict) else None
						if author:
							md_lines.append(f"- \"{txt}\" — *{author}*")
						else:
							md_lines.append(f"- \"{txt}\"")
					except Exception:
						md_lines.append(f"- {str(q)}")
				st.markdown('\n'.join(md_lines))
		elif text_val:
			# Show extracted text in a large text area but clipped for performance
			display_text = text_val if len(text_val) <= 20000 else text_val[:20000] + '\n\n...[truncated]'
			st.text_area('Extracted Text', value=display_text, height=300)
		else:
			st.write('_(no extracted text or quotes)')

		# AI Analysis
		st.markdown('### 🧠 AI Analysis')
		analysis = None
		if isinstance(data, dict):
			analysis = data.get('analysis') or data.get('ai') or data.get('nlp')

		if not analysis:
			st.write('_(no AI analysis available)')
		else:
			# Summary
			summary = None
			sentiment = None
			keywords = None
			if isinstance(analysis, dict):
				summary = analysis.get('summary') or analysis.get('abstract')
				sentiment = analysis.get('sentiment')
				keywords = analysis.get('keywords') or analysis.get('key_phrases')

			if summary:
				st.markdown('#### 📝 Summary')
				st.write(summary)
			else:
				st.write('_(no summary provided)')

			if sentiment:
				st.markdown('#### 😊 Sentiment')
				# If sentiment is a dict with score/label, display nicely
				if isinstance(sentiment, dict):
					lab = sentiment.get('label') or sentiment.get('sentiment') or ''
					score = sentiment.get('score') or sentiment.get('polarity')
					if score is not None:
						st.write(f"{lab} (score: {score})")
					else:
						st.write(lab)
				else:
					st.write(str(sentiment))
			else:
				st.write('_(no sentiment data)')

			if keywords:
				st.markdown('#### 🔑 Keywords')
				# keywords may be list or comma-separated string
				if isinstance(keywords, str):
					kw_list = [k.strip() for k in keywords.split(',') if k.strip()]
				elif isinstance(keywords, list):
					kw_list = keywords
				else:
					kw_list = [str(keywords)]
				if kw_list:
					st.write(', '.join([f'`{k}`' for k in kw_list]))
				else:
					st.write('_(no keywords detected)')
			else:
				st.write('_(no keywords)')

		# Optional: display raw JSON for debugging
		if st.checkbox('Show raw response JSON', value=False):
			try:
				st.json(data)
			except Exception:
				st.write(data)

st.set_page_config(page_title="Web Content Analyzer", page_icon="🔍")
st.title("Web Content Analyzer")
st.write("✅ Frontend is running successfully!")

debug = st.checkbox('Enable debug output', value=False)
if debug:
	st.write('Debug: frontend start')
	ping = ping_backend()
	st.write('Backend ping:', ping)
	if import_errors:
		st.write('Import errors detected:')
		for k, v in import_errors.items():
			st.write(f"{k}: {v}")

# Sample URL input and run extraction (via backend HTTP /extract)
st.header('Backend content extraction')
sample_url = st.text_input('Sample URL for extraction', value='https://example.com')
# Sidebar settings
st.sidebar.header('Settings')
backend_url = st.sidebar.text_input('Backend base URL', value='http://localhost:8000')
model_choice = st.sidebar.selectbox('Model', options=['mock', 'gpt-4', 'gpt-4o'], index=0)

if st.button('Run extraction'):
	# Validate URL first
	if not is_valid_url(sample_url):
		st.error('Please enter a valid http/https URL')
	else:
		try:
			with st.spinner('Analyzing...'):
				resp = requests.post(f"{backend_url.rstrip('/')}/analyze", json={"url": sample_url, 'model': model_choice}, timeout=20)
				resp.raise_for_status()
				data = resp.json()
				if not data:
					st.error('Backend returned no data')
				elif data.get('error'):
					st.error(f"Backend error: {data.get('error')}")
				else:
					display_results(data)
		except requests.RequestException as ex:
			st.error(f'Network error calling backend: {ex}')
		except Exception as ex:
			st.error(f'Error: {ex}')

# New: Streamlit form for Analyze Content
st.header('Analyze Content (Form)')
with st.form('analyze_form'):
	form_url = st.text_input('Enter URL to analyze', value='https://example.com')
	analyze_submit = st.form_submit_button('Analyze Content')

if analyze_submit:
	if not is_valid_url(form_url):
		st.error('Please enter a valid http/https URL')
	else:
		try:
			with st.spinner('Analyzing...'):
				resp = requests.post(f"{backend_url.rstrip('/')}/analyze", json={"url": form_url, 'model': model_choice}, timeout=30)
				resp.raise_for_status()
				data = resp.json()
				if not data:
					st.error('Backend returned no data')
				elif data.get('error'):
					st.error(f"Backend error: {data.get('error')}")
				else:
					display_results(data)
		except requests.RequestException as e:
			st.error(f'Network error calling backend: {e}')
		except Exception as ex:
			st.error(f'Unexpected error: {ex}')

# Local wrappers (only if modules were imported successfully)
st.header('Local backend wrappers (optional)')
if ScraperService and ContentExtractor:
	local_url = st.text_input('Local URL for wrapper test', value='https://example.com')
	if st.button('Run local scrape+extract'):
		# validate local URL
		if not is_valid_url(local_url):
			st.error('Please enter a valid http/https URL for local wrapper')
		else:
			try:
				with st.spinner('Running local scrape+extract...'):
					scraper = ScraperService()
					scraped = scraper.scrape_url(local_url)
					if not scraped:
						st.error('Scraper returned no content')
					else:
						extractor = ContentExtractor()
						extracted = extractor.extract(scraped.html)
						if extracted:
							result = {
								'title': extracted.title,
								'text': extracted.text,
								'metadata': getattr(extracted, 'metadata', {})
							}
							display_results(result)
						else:
							st.error('Extraction failed')
			except Exception as e:
				st.error(f'Local wrapper error: {e}')
else:
	st.write('Local scraper/processor wrappers not available (imports failed).')


## E2E Quick Test
st.header('E2E Quick Test')
e2e_url = st.text_input('Test URL', value='https://example.com', key='e2e_url')
if st.button('Run E2E Quick Test'):
	if not is_valid_url(e2e_url):
		st.error('Please enter a valid http/https URL')
	else:
		try:
			with st.spinner('Analyzing...'):
				resp = requests.post(f"{backend_url.rstrip('/')}/analyze", json={"url": e2e_url}, timeout=30)
				resp.raise_for_status()
				data = resp.json()
				if not data:
					st.error('Backend returned no data')
				elif data.get('error'):
					st.error(f"Backend error: {data.get('error')}")
				else:
					display_results(data)
					st.success('✅ End-to-End test passed')
		except Exception as e:
			st.error(f'E2E test failed: {e}')
