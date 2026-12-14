"""GitLab -> AAP 2.6 workflow launcher; manual mode requires no API access."""
import json
import os
import ssl
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPSHandler, HTTPRedirectHandler


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def metadata(env):
    flag = env.get('SIMULATE_DEPLOYMENT_FAILURE', 'false').lower()
    if flag not in ('true', 'false'):
        raise ValueError('SIMULATE_DEPLOYMENT_FAILURE must be true or false')
    return {
        'git_commit': env.get('CI_COMMIT_SHA', ''),
        'git_branch': env.get('CI_COMMIT_BRANCH', ''),
        'pipeline_id': env.get('CI_PIPELINE_ID', 'manual-run'),
        'requested_by': env.get('GITLAB_USER_LOGIN', 'manual-run'),
        'simulate_deployment_failure': flag == 'true',
    }


def api_base(value):
    url = value.rstrip('/')
    if '://' not in url:
        url = 'https://' + url
    parts = urlsplit(url)
    if (parts.scheme != 'https' or not parts.hostname or parts.username
            or parts.password or parts.path or parts.query or parts.fragment):
        raise ValueError('AAP_URL must be the HTTPS gateway origin, without an API path')
    return url + '/api/controller/v2'


def api_client(token, ca_file=None):
    opener = build_opener(HTTPSHandler(context=ssl.create_default_context(cafile=ca_file)), NoRedirect())

    def request(url, method='GET', payload=None):
        data = None if payload is None else json.dumps(payload).encode('utf-8')
        req = Request(url, data=data, method=method, headers={
            'Authorization': f'Bearer {token}', 'Content-Type': 'application/json',
            'Accept': 'application/json',
        })
        try:
            with opener.open(req, timeout=30) as response:
                return json.load(response)
        except HTTPError as exc:
            # Limit output and remove the API token if an upstream service echoes it.
            detail = exc.read(1500).decode('utf-8', errors='replace').replace(token, '[REDACTED]')
            raise RuntimeError(f'AAP returned HTTP {exc.code}: {detail}') from None
        except URLError as exc:
            raise RuntimeError(f'AAP connection failed: {exc.reason}') from None
    return request


def launch_and_wait(request, base, template_id, variables, timeout=600, poll=5, clock=time.monotonic, sleep=time.sleep):
    launch = request(f'{base}/workflow_job_templates/{template_id}/launch/', 'POST', {'extra_vars': variables})
    job_id = launch.get('id')
    if not isinstance(job_id, int) or job_id < 1:
        raise RuntimeError('AAP response did not contain a workflow job ID')
    print(f'AAP workflow job ID: {job_id}', flush=True)
    if launch.get('ignored_fields'):
        raise RuntimeError('AAP ignored launch fields. Check workflow Variables prompt/survey. A workflow may already be running.')
    deadline = clock() + timeout
    while clock() < deadline:
        job = request(f'{base}/workflow_jobs/{job_id}/')
        status = job.get('status', 'unknown')
        print(f'AAP workflow {job_id}: {status}', flush=True)
        if status == 'successful':
            return job_id
        if status in {'failed', 'error', 'canceled'}:
            raise RuntimeError(f'AAP workflow {job_id} ended with {status}')
        sleep(poll)
    raise RuntimeError(f'Timed out waiting for workflow {job_id}; it may still be running in AAP')


def main():
    variables = metadata(os.environ)
    Path('aap-deployment.json').write_text(json.dumps(variables, indent=2) + '\n')
    mode = os.getenv('AAP_TRIGGER_MODE', 'manual')
    if mode == 'manual':
        print('CI checks passed. READY FOR MANUAL AAP HANDOFF (no workflow launched).')
        print(json.dumps(variables, indent=2))
        return 0
    if mode != 'api':
        raise ValueError('AAP_TRIGGER_MODE must be manual or api')
    missing = [key for key in ('AAP_URL', 'AAP_TOKEN', 'AAP_WORKFLOW_ID') if not os.getenv(key)]
    if missing:
        raise ValueError('Missing CI variables: ' + ', '.join(missing))
    template_id = int(os.environ['AAP_WORKFLOW_ID'])
    if template_id < 1:
        raise ValueError('AAP_WORKFLOW_ID must be positive')
    base = api_base(os.environ['AAP_URL'])
    request = api_client(os.environ['AAP_TOKEN'], os.getenv('AAP_CA_FILE') or None)
    info = request(f'{base}/workflow_job_templates/{template_id}/launch/')
    if not info.get('ask_variables_on_launch') and not info.get('survey_enabled'):
        raise RuntimeError('Enable Variables: Prompt on launch or an appropriate survey on the workflow')
    timeout = int(os.getenv('AAP_TIMEOUT_SECONDS', '600'))
    if not 1 <= timeout <= 1000:
        raise ValueError('AAP_TIMEOUT_SECONDS must be 1–1000')
    launch_and_wait(request, base, template_id, variables, timeout=timeout)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, RuntimeError, OSError) as error:
        print(f'ERROR: {error}', file=sys.stderr)
        sys.exit(1)
