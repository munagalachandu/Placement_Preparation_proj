import re
import httpx
from bs4 import BeautifulSoup
from app.config import settings


class GitHubClient:
    async def sync(self, value):
        username = self.extract(value)
        if not username:
            raise ValueError('Invalid GitHub URL/username')

        headers = {
            'Accept': 'application/vnd.github+json',
            'X-GitHub-Api-Version': '2026-03-10',
        }
        if settings.github_token:
            headers['Authorization'] = f'Bearer {settings.github_token}'

        async with httpx.AsyncClient(timeout=25, headers=headers) as c:
            u = await c.get(f'https://api.github.com/users/{username}')
            u.raise_for_status()
            user = u.json()

            r = await c.get(
                f'https://api.github.com/users/{username}/repos',
                params={'per_page': 100, 'sort': 'updated'},
            )
            r.raise_for_status()
            repos = r.json()

            enriched = []
            for repo in repos[:50]:
                lang = {}
                if repo.get('languages_url'):
                    lr = await c.get(repo['languages_url'])
                    if lr.is_success:
                        lang = lr.json()

                enriched.append({
                    'name': repo['name'],
                    'description': repo.get('description') or '',
                    'url': repo['html_url'],
                    'stars': repo.get('stargazers_count', 0),
                    'forks': repo.get('forks_count', 0),
                    'languages': lang,
                    'updated_at': repo.get('updated_at'),
                })

        return {
            'username': username,
            'profile': {
                'name': user.get('name'),
                'bio': user.get('bio'),
                'public_repos': user.get('public_repos'),
                'followers': user.get('followers'),
                'profile_url': user.get('html_url'),
            },
            'repositories': enriched,
        }

    def extract(self, value):
        m = re.search(r'github\.com/([A-Za-z0-9-]+)', value or '')
        return m.group(1) if m else (value.strip().strip('/') if value else '')


class LeetCodeClient:
    """Small public-profile client for LeetCode's web GraphQL endpoint.

    LeetCode does not provide a stable documented public API.  Its GraphQL
    endpoint is an internal web endpoint, so queries can change.  Keep the
    query minimal and handle GraphQL errors explicitly instead of allowing a
    raw 400 response to bubble up to the frontend.
    """

    endpoint = 'https://leetcode.com/graphql'

    # This uses the current public-profile fields that are also visible on
    # LeetCode profile pages.  In particular, use `submitStats`, not the old
    # `submitStatsGlobal` field.
    query = '''
    query userProfile($username: String!) {
      matchedUser(username: $username) {
        username
        profile {
          realName
          ranking
          reputation
        }
        submitStats {
          acSubmissionNum {
            difficulty
            count
            submissions
          }
        }
      }
      userContestRanking(username: $username) {
        rating
        globalRanking
        attendedContestsCount
        topPercentage
      }
    }
    '''

    # Minimal fallback. This is intentionally smaller so a schema change in
    # contest/profile fields does not make the whole integration unusable.
    fallback_query = '''
    query userProfile($username: String!) {
      matchedUser(username: $username) {
        username
        profile {
          realName
          ranking
        }
        submitStats {
          acSubmissionNum {
            difficulty
            count
            submissions
          }
        }
      }
    }
    '''

    async def sync(self, value):
        username = self.extract(value)
        if not username:
            raise ValueError('Invalid LeetCode username/URL')

        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            'Origin': 'https://leetcode.com',
            'Referer': f'https://leetcode.com/u/{username}/',
            'User-Agent': (
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/131.0.0.0 Safari/537.36'
            ),
        }

        async with httpx.AsyncClient(
            timeout=25,
            follow_redirects=True,
            headers=headers,
        ) as client:
            data = await self._request(client, self.query, username)

            # If LeetCode rejects the larger query because a field changed,
            # retry once with only the stable public-profile fields.
            if data.get('errors'):
                data = await self._request(client, self.fallback_query, username)

        if data.get('errors'):
            message = self._graphql_error_message(data['errors'])
            raise ValueError(f'LeetCode GraphQL error: {message}')

        payload = data.get('data') or {}
        user = payload.get('matchedUser')

        if not user:
            raise ValueError(
                f'LeetCode user "{username}" was not found or the profile is unavailable'
            )

        return {
            'username': username,
            'profile': user.get('profile') or {},
            'stats': (user.get('submitStats') or {}).get('acSubmissionNum', []),
            'contest': payload.get('userContestRanking') or {},
        }

    async def _request(self, client, query, username):
        response = await client.post(
            self.endpoint,
            json={
                'query': query,
                'variables': {'username': username},
            },
        )

        # GraphQL can return a useful `errors` payload even when the HTTP
        # status is 200. For non-2xx responses, preserve the server response
        # where possible rather than raising an opaque httpx 400 error.
        try:
            body = response.json()
        except ValueError:
            body = None

        if body is not None:
            return body

        if response.status_code >= 400:
            raise ValueError(
                f'LeetCode returned HTTP {response.status_code}. '
                'The public GraphQL endpoint may be temporarily unavailable.'
            )

        response.raise_for_status()
        return {}

    @staticmethod
    def _graphql_error_message(errors):
        messages = []
        for error in errors or []:
            if isinstance(error, dict) and error.get('message'):
                messages.append(str(error['message']))
        return '; '.join(messages) or 'Unknown GraphQL error'

    def extract(self, value):
        value = (value or '').strip()
        m = re.search(
            r'(?:https?://)?(?:www\.)?leetcode\.com/u?/([A-Za-z0-9_-]+)',
            value,
            re.IGNORECASE,
        )
        return m.group(1) if m else value.strip('/')


async def fetch_url(url):
    if not re.match(r'^https?://', url):
        raise ValueError('URL must start with http:// or https://')

    async with httpx.AsyncClient(
        timeout=25,
        follow_redirects=True,
        headers={'User-Agent': 'Mozilla/5.0 PlacementIntelligence/1.0'},
    ) as c:
        r = await c.get(url)
        r.raise_for_status()
        html = r.text

    soup = BeautifulSoup(html, 'html.parser')
    for x in soup(['script', 'style', 'noscript']):
        x.decompose()

    text = '\n'.join(x.strip() for x in soup.stripped_strings)

    return {
        'url': str(r.url),
        'title': soup.title.string.strip() if soup.title and soup.title.string else '',
        'text': text[:200000],
        'status': r.status_code,
    }



async def search_public_web(query, limit=8):
    """Discover public company/interview preparation pages without requiring URLs."""
    from urllib.parse import quote_plus, urlparse, parse_qs
    import re as _re
    search_url=f'https://html.duckduckgo.com/html/?q={quote_plus(query)}'
    headers={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36'}
    async with httpx.AsyncClient(timeout=15,follow_redirects=True,headers=headers) as client:
        r=await client.get(search_url)
        r.raise_for_status()
        html=r.text
    soup=BeautifulSoup(html,'html.parser')
    out=[];seen=set()
    for a in soup.select('a.result__a'):
        href=a.get('href','')
        title=' '.join(a.stripped_strings)
        if href.startswith('//'): href='https:'+href
        if 'duckduckgo.com/l/' in href:
            try: href=parse_qs(urlparse(href).query).get('uddg',[''])[0]
            except Exception: pass
        if not href.startswith('http') or 'duckduckgo.com' in urlparse(href).netloc: continue
        href=_re.sub(r'&rut=[^&]+','',href)
        if href in seen: continue
        seen.add(href);out.append({'url':href,'title':title})
        if len(out)>=limit: break
    return out

github = GitHubClient()
leetcode = LeetCodeClient()
