const $ = id => document.getElementById(id);
let tabId = null;
let supported = false;
let tabURL = null;
let state = null;
let busy = false;
let initialized = false;
let authenticated = false;
const running = new Set(['preparing','detecting','mapping','populating','validating','saving']);
const review = new Set(['awaiting_review','review_required','ready_for_review']);
const savedStages = new Set(['review_required','ready_for_review']);
const stages = {preparing:'Preparing application…',detecting:'Detecting fields…',mapping:'Mapping fields…',populating:'Populating fields…',awaiting_review:'Autofill complete. Attach your resume and review.',validating:'Validating fields…',saving:'Saving results…',review_required:'Saved — manual review required.',ready_for_review:'Saved — ready for review.',completed:'Manual submission recorded.',error:'Workflow error.'};
function normalized(url) { try { const u = new URL(url); return u.origin + u.pathname.replace(/\/+$/, ''); } catch { return null; } }
function supportedURL(url) { try { const u = new URL(url); return u.protocol === 'https:' && ['boards.greenhouse.io','job-boards.greenhouse.io'].includes(u.hostname) && /^\/[\w-]+\/jobs\/\d+\/?$/.test(u.pathname); } catch { return false; } }
function showError(message) { $('error').textContent = message || ''; $('error').hidden = !message; }
function render() {
  const stage = state?.stage;
  const samePage = supported && (!state || normalized(state.applicationUrl) === normalized(tabURL));
  const locked = busy || running.has(stage);
  const completed = stage === 'completed' || state?.submissionStatus === 'submitted';
  $('page').textContent = supported ? 'Greenhouse application detected' : 'Open a supported Greenhouse job page to start.';
  $('job').textContent = samePage && state?.listingTitle ? state.listingTitle : '';
  $('status').textContent = stages[stage] || 'Ready to start.';
  for (const [id,key] of Object.entries({total:'totalFields',mapped:'mappedCount',populated:'populatedFields',verified:'verifiedFields',manual:'manualReviewCount'})) $(''+id).textContent = state?.[key] ?? '—';
  $('resume').textContent = state?.resumeUploaded == null ? '—' : state.resumeUploaded ? 'Attached' : 'Not attached';
  $('submission').textContent = 'Submission: ' + (state?.submissionStatus || '—');
  $("start").disabled =
    !authenticated ||
    !initialized ||
    !supported ||
    locked ||
    (samePage && completed);

  $("validate").disabled =
      !authenticated ||
      !initialized ||
      !samePage ||
      locked ||
      completed ||
      !review.has(stage);

  $("confirmed").disabled =
      !authenticated ||
      !initialized ||
      locked ||
      completed ||
      !savedStages.has(stage);

  $("confirm").disabled =
      $("confirmed").disabled ||
      !$("confirmed").checked;

  $("logout-button").disabled = locked;
  $('confirm').disabled = $('confirmed').disabled || !$('confirmed').checked;
  if ($('confirmed').disabled) $('confirmed').checked = false;
  if (state?.error) showError(state.error);
}
async function request(action, extra = {}) {
  const response = await chrome.runtime.sendMessage({action,tabId,...extra});
  if (!response?.success) throw new Error(response?.error || 'Background operation failed.');
  return response.result;
}
async function perform(action, extra) {
  if (busy) return;
  busy = true; showError(''); render();
  try { state = await request(action,extra); }
  catch (error) { showError(error.message); try { state = await request('GET_WORKFLOW_STATE'); } catch {} }
  finally { busy = false; render(); }
}
$('confirmed').addEventListener('change',render);
$('start').addEventListener('click',async () => {
  if (state && normalized(state.applicationUrl) === normalized(tabURL) && !window.confirm('Start autofill again for this page? Existing saved field results may be replaced.')) return;
  await perform('START_AUTOFILL');
});
$('validate').addEventListener('click',() => perform('VALIDATE_AND_SAVE'));
$('confirm').addEventListener('click',() => {
  if (!$('confirmed').checked || !savedStages.has(state?.stage)) return;
  if (window.confirm('Record manual submission for ' + state.applicationUrl + '? Only continue if you actually submitted this application.')) perform('CONFIRM_MANUAL_SUBMISSION',{confirmed:true});
});
chrome.storage.onChanged.addListener((changes,area) => {
  if (area !== 'session' || tabId === null) return;
  const change = changes[`autofill_state_${tabId}`];
  if (change) { state = change.newValue || null; render(); }
});

async function refreshAuthentication() {

    authenticated =
        await isExtensionAuthenticated();

    $("login-form").hidden = authenticated;

    $("logout-button").hidden = !authenticated;

    render();
}


$("login-form").addEventListener(
    "submit",
    async (event) => {

        event.preventDefault();

        const email = $("login-email").value.trim();
        const password = $("login-password").value;

        $("login-button").disabled = true;

        showError("");

        try {

            await loginExtension(email, password);

            $("login-password").value = "";

            await refreshAuthentication();

        } catch (error) {

            showError(error.message);

        } finally {

            $("login-button").disabled = false;

        }
    }
);


$("logout-button").addEventListener(
    "click",
    async () => {

        if (busy || running.has(state?.stage)) return;

        await logoutExtension();

        state = null;

        showError("");

        await refreshAuthentication();
    }
);


chrome.storage.onChanged.addListener(
    (changes, area) => {

        if (
            area === "session" &&
            changes.accessToken
        ) {
            void refreshAuthentication();
        }
    }
);
async function init() {
  try {
    const [tab] = await chrome.tabs.query({active:true,currentWindow:true});
    if (!Number.isInteger(tab?.id)) throw new Error('No active tab.');
    tabId = tab.id; tabURL = tab.url; supported = supportedURL(tabURL);
    state = await request('GET_WORKFLOW_STATE');
    initialized = true;
  } catch (error) { showError(error.message); }
  render();
}

async function initializePopup() {

    await refreshAuthentication();

    await init();
}

initializePopup();