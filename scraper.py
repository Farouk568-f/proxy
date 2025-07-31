import requests
from bs4 import BeautifulSoup
from urllib.parse import quote_plus
import sys
import re
import argparse
from difflib import SequenceMatcher
import json

# --- الإعدادات ---
GEMINI_API_KEY = "AIzaSyCURHZWKP9b-GvzcQX7Mn3HmowuPO3gEis"  # Your Gemini key
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Linux; Android 6.0; Nexus 5 Build/MRA58N) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Mobile Safari/537.36',
    'Referer': 'https://tv1.egydead.live/',
    'Accept': '*/*',
    'Accept-Encoding': 'gzip, deflate, br, zstd',
    'Accept-Language': 'en-US,en;q=0.8,ar;q=0.6',
    'Accept-Charset': 'utf-8',
    'Sec-Fetch-Dest': 'empty',
    'Sec-Fetch-Mode': 'cors',
    'Sec-Fetch-Site': 'same-origin',
    'Sec-GPC': '1'
}
genai = None
try:
    import google.generativeai as genai
    if GEMINI_API_KEY:
        genai.configure(api_key=GEMINI_API_KEY)
except (ImportError, Exception) as e:
    sys.stderr.write(f"DEBUG: Could not initialize Google Gemini AI. It will be disabled. Error: {e}\n")
    genai = None

# --- الدوال المساعدة (بدون تغيير) ---
def unpack_javascript(packed_script):
    try:
        match = re.search(r"eval\(function\(p,a,c,k,e,d\)\{.*return p\}\('(?P<p>.+?)',(?P<a>\d+),(?P<c>\d+),'(?P<k>.+?)'\.split\('\|'\)", packed_script)
        if not match: return None
        p, a, c, k = match.groups(); a, c = int(a), int(c); k = k.split('|'); d = {}
        def to_base(n, base):
            return to_base(n // base, base) + "0123456789abcdefghijklmnopqrstuvwxyz"[n % base] if n > 0 else ""
        while c > 0:
            c -= 1; radix_c = to_base(c, a) or '0'
            if k[c]: d[radix_c] = k[c]
        return re.sub(r'\b\w+\b', lambda m: d.get(m.group(0), m.group(0)), p)
    except Exception: return None

# --- START: MODIFIED AI Analysis ---
def analyze_results_with_gemini(query, year, media_type, episode_num, results):
    if not genai or not results: return None
    
    model = genai.GenerativeModel('gemini-1.5-flash')
    sys.stderr.write(f"DEBUG: Attempting Gemini analysis...\n")

    context_hint = ""
    if 'avatar' in query.lower() and 'last airbender' in query.lower():
        if year and int(year) < 2015:
            context_hint = "User wants the original ANIMATED series (2005-2008). Strongly prefer results with 'كرتون' (cartoon) in the title. Avoid the 2024 live-action series and the 2010 movie."
        elif year and int(year) > 2020:
            context_hint = "User wants the new LIVE-ACTION series (2024). Avoid the original cartoon and the 2010 movie."

    formatted_results = "\n".join([f"id:{i}, title:\"{res['title']}\"" for i, res in enumerate(results)])
    
    prompt = f"""You are an expert search results analyzer for a media streaming service. Your task is to find the single best match for the user's query.

USER'S REQUEST:
- Title: "{query}"
- Media Type: {media_type}
- Release Year: {year or 'Not specified'}
- Episode Requested: {episode_num or 'N/A (could be a movie or the main series page)'}
- IMPORTANT CONTEXT: {context_hint or 'None'}

SEARCH RESULTS FROM WEBSITE:
{formatted_results}

ANALYSIS INSTRUCTIONS:
1.  **Consider Aliases**: Be aware of alternate titles. For example, 'Case Closed' is the same as 'Detective Conan'. A match on a known alias is a very strong signal.
2.  **Prioritize Page Type for TV Shows (CRITICAL)**: A result leading to a season/series page (e.g., contains 'الموسم كامل', 'جميع مواسم', or just the series title) is STRONGLY PREFERRED over a result that links to a single episode (e.g., contains 'الحلقة 3'). The goal is to land on a page that LISTS episodes. If no such page exists and all results are direct episode links, it's acceptable to choose the best matching episode link.
3.  **Analyze Titles**: Match the query title as closely as possible, considering the above rules.

Your JSON output MUST be a single JSON object with the following format:
{{"best_choice_id": <id_number>, "confidence": <score from 0.0 to 1.0>, "reasoning": "A brief explanation for your choice."}}
"""

    try:
        response = model.generate_content(prompt)
        raw_text = response.text
        json_match = re.search(r'\{.*\}', raw_text, re.DOTALL)
        if not json_match:
            raise ValueError("No JSON object found in Gemini response")
        decision = json.loads(json_match.group(0))
        sys.stderr.write(f"DEBUG: Gemini Reason: {decision.get('reasoning', 'N/A')}\n")
        return decision
    except Exception as e:
        sys.stderr.write(f"DEBUG: Gemini analysis failed: {e}\n")
        if 'response' in locals():
            sys.stderr.write(f"DEBUG: Gemini raw response:\n{response.text}\n")
        return None
# --- END: MODIFIED AI Analysis ---

# --- START: MODIFIED Traditional Search ---
def find_best_match_traditional(results, query, year, media_type):
    best = {'score': -1, 'result': None}
    
    # NEW: Add alias mapping
    aliases = {
        "case closed": "detective conan",
    }
    
    query_lower = query.lower()
    aliased_query = aliases.get(query_lower, query_lower)

    for r in results:
        title_lower = r['title'].lower()
        
        # Check both original and aliased query
        score1 = SequenceMatcher(None, query_lower, title_lower).ratio()
        score2 = SequenceMatcher(None, aliased_query, title_lower).ratio()
        score = max(score1, score2)

        if year and str(year) in r['title']:
            score += 0.2
        
        if media_type == 'tv':
            # Heavily prefer series/season pages
            if 'جميع مواسم' in title_lower or '/serie/' in r['url']:
                score += 0.4
            elif ('موسم' in title_lower or '/season/' in r['url']) and not ('الحلقة' in r['title'] or '/episode/' in r['url']):
                score += 0.3
            # Penalize direct episode links if we're looking for a series entry point
            elif 'الحلقة' in r['title'] or '/episode/' in r['url']:
                score -= 0.5 

        if score > best['score']:
            best = {'score': score, 'result': r}
            
    return best['result'] if best['score'] > 0.3 else None
# --- END: MODIFIED Traditional Search ---

# --- START: MODIFIED CORE FUNCTION ---
def process_search_results(all_results, base_query, full_query, media_type, year, season_num, episode_num):
    if not all_results: return None

    analysis_list = all_results

    if media_type == 'tv':
        season_pages = []
        for r in all_results:
            title_lower = r['title'].lower()
            url_lower = r['url'].lower()
            if ('موسم' in title_lower or '/serie/' in url_lower or '/season/' in url_lower) and 'الحلقة' not in r['title'] and '/episode/' not in url_lower:
                season_pages.append(r)
        
        if season_pages:
            sys.stderr.write(f"INFO: Found {len(season_pages)} potential season/series pages. Prioritizing these.\n")
            analysis_list = season_pages
        else:
            sys.stderr.write("WARN: No clear season/series pages found in search results. Analyzing all results (could be a list of episodes).\n")

    gemini_decision = analyze_results_with_gemini(base_query, year, media_type, episode_num, analysis_list)
    
    if gemini_decision and gemini_decision.get('confidence', 0) > 0.6:
        best_id = gemini_decision.get('best_choice_id')
        if isinstance(best_id, int) and 0 <= best_id < len(analysis_list):
            chosen = analysis_list[best_id]
            sys.stderr.write(f"INFO: Gemini AI chose: \"{chosen['title']}\" with confidence {gemini_decision.get('confidence')}\n")
            return chosen['url']

    sys.stderr.write("DEBUG: Gemini confidence low or failed. Falling back to traditional search.\n")
    match = find_best_match_traditional(analysis_list, full_query, year, media_type)
    if match:
        sys.stderr.write(f"INFO: Traditional search chose: \"{match['title']}\"\n")
        return match['url']
    
    if analysis_list:
        sys.stderr.write("WARN: No definitive match found. Selecting first available result from (filtered) list.\n")
        return analysis_list[0]['url']
        
    if not analysis_list and all_results:
        sys.stderr.write("WARN: Filtered list was empty. Falling back to first result of the original list.\n")
        return all_results[0]['url']

    return None
# --- END: MODIFIED CORE FUNCTION ---

# استبدل الدالة القديمة بهذه
def make_request(url, method='GET', data=None, verify=True): # لاحظ إضافة verify=True كقيمة افتراضية
    try:
        session = requests.Session()
        session.headers.update(HEADERS)
        
        # إضافة cookies مطابقة للموقع الأصلي
        session.cookies.set('lang', '1', domain='.egydead.live')
        
        if method == 'POST':
            res = session.post(url, data=data, timeout=20, verify=verify) # مرر قيمة verify هنا
        else:
            res = session.get(url, timeout=20, verify=verify) # ومرر قيمة verify هنا
        res.raise_for_status()
        
        # إصلاح encoding
        res.encoding = 'utf-8'
        
        return res
    except requests.exceptions.RequestException as e:
        sys.stderr.write(f"DEBUG: Request to {url} failed: {e}\n")
        return None

# استبدل الدالة القديمة بهذه
def extract_m3u8(server_url):
    # استدع الدالة المساعدة مع تعطيل التحقق من شهادة الأمان خصيصًا لهذه الخطوة
    res = make_request(server_url, verify=False)
    if not res: return None
    source = unpack_javascript(res.text) or res.text
    matches = re.findall(r'["\'](https?://[^\s"\']+master\.m3u8[^\s"\']*)["\']', source)
    if matches: return matches[0]
    soup = BeautifulSoup(source, 'html.parser')
    iframe = soup.find('iframe', src=re.compile(r'master\.m3u8'))
    return iframe['src'] if iframe else None

# --- Provider Logic ---
def search_egydead(base_query, full_query, mt, year, season, ep):
    sys.stderr.write(f"DEBUG: Attempting specific search for: '{full_query}'\n")
    
    # استخدام URL encoding صحيح
    encoded_query = quote_plus(full_query.encode('utf-8'))
    res = make_request(f"https://tv1.egydead.live/?s={encoded_query}")
    results = []
    if res:
        soup = BeautifulSoup(res.content, 'html.parser')
        results = [{'title': i.find('h1').text.strip(), 'url': i.find('a')['href']} for i in soup.find_all('li', 'movieItem')]

    if not results:
        # NEW: If specific search fails, try aliased base query
        aliases = {"case closed": "detective conan"}
        aliased_query = aliases.get(base_query.lower(), base_query)
        
        sys.stderr.write(f"DEBUG: Specific search failed. Falling back to base query: '{aliased_query}'\n")
        encoded_base_query = quote_plus(aliased_query.encode('utf-8'))
        res = make_request(f"https://tv1.egydead.live/?s={encoded_base_query}")
        if res:
            soup = BeautifulSoup(res.content, 'html.parser')
            results = [{'title': i.find('h1').text.strip(), 'url': i.find('a')['href']} for i in soup.find_all('li', 'movieItem')]

    if not results:
        sys.stderr.write("ERROR: Both searches returned no results.\n")
        return None
    return process_search_results(results, base_query, full_query, mt, year, season, ep)

# --- START: HEAVILY MODIFIED EGYDEAD NAVIGATION LOGIC ---
def navigate_egydead(url, season=None, episode=None):
    if not url: return None

    # NEW: URL Reconstruction logic for direct episode links from search
    if episode and '/episode/' in url:
        # This means the search result was a direct link to an episode.
        # We don't need to navigate, just reconstruct the URL for the desired episode.
        try:
            reconstructed_url = re.sub(r'(الحلقة-)\d+', f'\\g<1>{episode}', url)
            if reconstructed_url == url: # If regex didn't change anything, try another pattern
                 reconstructed_url = re.sub(r'(episode-)\d+', f'\\g<1>{episode}', url)

            sys.stderr.write(f"INFO: [EgyDead] Direct episode link detected. Reconstructing for episode {episode}: {reconstructed_url}\n")
            return reconstructed_url
        except Exception as e:
            sys.stderr.write(f"ERROR: [EgyDead] Failed to reconstruct URL: {e}\n")
            # Fall through to normal navigation as a backup
    
    sys.stderr.write(f"DEBUG: [EgyDead] Navigating initial URL: {url}\n")
    res = make_request(url)
    if not res: return None
    soup = BeautifulSoup(res.content, 'html.parser')
    current_url = res.url

    # Check for "All Seasons" page
    season_list_header = soup.find('h1', class_='TitleMaster', string=lambda t: t and 'مواسم المسلسل' in t.get_text(strip=True))
    if season and ('/serie/' in current_url or season_list_header):
        sys.stderr.write(f"INFO: [EgyDead] 'All Seasons' page detected. Looking for season {season}...\n")
        s_map = {'1':'الاول', '2':'الثاني', '3':'الثالث', '4':'الرابع', '5':'الخامس', '6':'السادس'} # etc.
        target_season_text = f"الموسم {s_map.get(str(season), str(season))}"
        
        season_url = None
        for item in soup.find_all('li', class_='movieItem'):
            a_tag = item.find('a', href=True, title=re.compile(target_season_text, re.IGNORECASE))
            if a_tag:
                season_url = a_tag['href']
                sys.stderr.write(f"INFO: [EgyDead] Found season page URL: {season_url}\n")
                break
        
        if not season_url:
            sys.stderr.write(f"ERROR: [EgyDead] Could not find season {season} on the 'All Seasons' page.\n")
            return None

        sys.stderr.write(f"DEBUG: [EgyDead] Navigating to specific season page: {season_url}\n")
        res = make_request(season_url)
        if not res: return None
        soup = BeautifulSoup(res.content, 'html.parser')
        current_url = res.url

    # Standard episode search on the final page (season or movie page)
    if episode:
        eps_list_div = soup.find('div', 'EpsList')
        if eps_list_div:
            sys.stderr.write(f"DEBUG: [EgyDead] Found EpsList. Searching for episode {episode}...\n")
            for a in eps_list_div.find_all('a', href=True):
                if a.text.strip() == f"حلقه {episode}":
                    sys.stderr.write(f"INFO: [EgyDead] Found episode link: {a['href']}\n")
                    return a['href']
            sys.stderr.write(f"ERROR: [EgyDead] Could not find link for episode '{episode}' in the list.\n")
            return None
        else:
            # This is OK if we already reconstructed the URL. If not, it's an error.
            # The initial check for '/episode/' in url handles the main case.
            sys.stderr.write(f"WARN: [EgyDead] No EpsList found on page {current_url}, but continuing as it might be a direct watch page.\n")
            return current_url
    
    return current_url
# --- END: HEAVILY MODIFIED EGYDEAD NAVIGATION LOGIC ---


def extract_egydead(url):
    if not url: return None
    res = make_request(url, 'POST', {'View': '1'})
    if not res: return None
    soup = BeautifulSoup(res.text, 'html.parser')
    server_list = soup.find('ul', 'serversList')
    if not server_list: return None
    server_li = server_list.find('li', attrs={'data-link': True})
    return extract_m3u8(server_li['data-link']) if server_li else None

def search_cimawbas(base_query, full_query, mt, year, season, ep):
    res = make_request(f"https://cimawbas.org/?s={quote_plus(full_query)}")
    results = []
    if res:
        soup = BeautifulSoup(res.content, 'html.parser')
        results = [{'title': i.find('h3').text.strip(), 'url': i.find('a')['href']} for i in soup.find_all('li', 'Small--Box')]

    if not results:
        res = make_request(f"https://cimawbas.org/?s={quote_plus(base_query)}")
        if res:
            soup = BeautifulSoup(res.content, 'html.parser')
            results = [{'title': i.find('h3').text.strip(), 'url': i.find('a')['href']} for i in soup.find_all('li', 'Small--Box')]
    
    if not results:
        return None
    return process_search_results(results, base_query, full_query, mt, year, season, ep)

def navigate_cimawbas(url, season=None, episode=None):
    if not url: return None
    if not episode: return url.strip('/') + '/watch/'
    
    res = make_request(url)
    if not res: return None
    soup = BeautifulSoup(res.content, 'html.parser')
    episodes_container = soup.find('ul', 'EpisodesList')
    if episodes_container:
        for a in episodes_container.find_all('a', href=True):
            if re.search(r'\b(الحلقة|حلقة)\s+' + str(episode) + r'\b', a.text.strip()):
                episode_url = a['href']
                return episode_url.strip('/') + '/watch/'
        sys.stderr.write(f"ERROR: [CimaWbas] Could not find link for episode '{episode}' in the list.\n")
        return None
    return url.strip('/') + '/watch/'

def extract_cimawbas(url):
    if not url: return None
    res = make_request(url)
    if not res: return None
    soup = BeautifulSoup(res.content, 'html.parser')
    server_list = soup.find('ul', id='watch')
    if not server_list: return None
    server_li = server_list.find('li', attrs={'data-watch': True})
    return extract_m3u8(server_li['data-watch']) if server_li else None

# --- Main Flow ---
def run_scraper(query, media_type, year, season, episode, provider_order):
    base_query = query
    full_query = base_query
    if media_type == 'tv' and season:
        s_map = {'1':'الاول','2':'الثاني','3':'الثالث','4':'الرابع','5':'الخامس'}
        full_query = f"{base_query} الموسم {s_map.get(str(season), str(season))}"
    
    fns = {
        '1': ("EgyDead", search_egydead, navigate_egydead, extract_egydead),
        '2': ("CimaWbas", search_cimawbas, navigate_cimawbas, extract_cimawbas)
    }

    for provider_id in provider_order:
        provider_name, search, navigate, extract = fns[provider_id]
        sys.stderr.write(f"\n{'='*20}\nINFO: Trying Provider: {provider_name}\n{'='*20}\n")
        
        content_url = search(base_query, full_query, media_type, year, season, episode)
        if not content_url:
            sys.stderr.write(f"ERROR: Search phase failed for {provider_name}. Trying next...\n")
            continue
        
        watch_page_url = navigate(content_url, season=season, episode=episode)
        
        if not watch_page_url:
            sys.stderr.write(f"ERROR: Navigation phase failed for {provider_name}. Trying next...\n")
            continue

        final_link = extract(watch_page_url)
        if final_link:
            sys.stderr.write(f"SUCCESS: Found stream URL with {provider_name}!\n")
            return final_link
        else:
            sys.stderr.write(f"ERROR: Extraction phase failed for {provider_name}. Trying next...\n")
    
    return None

def main():
    parser = argparse.ArgumentParser(description="A flexible media stream scraper.")
    parser.add_argument('--title', required=True)
    parser.add_argument('--media-type', required=True, choices=['movie', 'tv'])
    parser.add_argument('--year', default=None)
    parser.add_argument('--season', default=None, type=int)
    parser.add_argument('--episode', default=None, type=int)
    parser.add_argument('--provider', default='1', choices=['1', '2'])
    args = parser.parse_args()
    
    start_provider = args.provider
    all_providers = ['1', '2']
    provider_order = [start_provider] + [p for p in all_providers if p != start_provider]
    
    link = run_scraper(args.title, args.media_type, args.year, args.season, args.episode, provider_order)
    
    if link:
        print(link)
        sys.exit(0)
    else:
        sys.stderr.write("FATAL: Could not retrieve a valid stream URL from any provider.\n")
        sys.exit(1)

if __name__ == "__main__":
    main()