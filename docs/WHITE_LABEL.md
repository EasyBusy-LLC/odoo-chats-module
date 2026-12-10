# Preparing a white-label copy (Odoo 19.0)

How to turn this folder into a copy of the module branded for a partner
(reference: `odoo/20.0-exabx-whitelabel`, made for exabx). Written for
developers and AI agents. Follow the steps in order; the checklist at the
end is the definition of done.

A white-label copy is delivered to the partner's client directly (not via
the Odoo marketplace). It keeps every technical name, so it behaves and
upgrades exactly like this module. Only what a user can see changes.

## 0. What you need from the team

- **Partner name**, exactly as it should appear (for example `exabx`, all
  lower case). Use the same spelling everywhere.
- **White-label key**: a UUID that identifies the partner in the Chats
  backend. The partner must already exist there; the key is not generated
  here. Ask the team for it.
- **Partner website URL** (for example `https://exabx.com`).
- **Square app icon**, PNG, 256x256 recommended. A wide logo shows tiny in
  Settings and the Apps list.

## 1. Copy the folder

```bash
cd odoo
cp -R 19.0 19.0-<partner>-whitelabel
find 19.0-<partner>-whitelabel -name __pycache__ -type d -prune -exec rm -rf {} +
```

Commit the plain copy first, before changing anything, so the white-label
changes show up as their own diff.

## 2. Key and website URL

Both are defined once, in
`easy_busy_chats/static/src/core/web/chats_plugin.js`, next to the other
exports:

```js
export const WHITE_LABEL_KEY = "<partner-uuid>";
export const WHITE_LABEL_WEBSITE_URL = "https://<partner-site>";
```

Pass them to the chats plugin in **both** places that open the chats:

| File | Call |
|---|---|
| `static/src/core/web/chats_client_action.js` | `window.renderChatsApp('chat_container_holder', { ... })` (the Chats page) |
| `static/src/core/web/chat_conversation_dialog.js` | `mountChats(this.targetId, { ... })` (the conversation dialog on contacts) |

Add to each options object, and import both constants from `./chats_plugin`:

```js
whiteLabelKey: WHITE_LABEL_KEY,
theme: {
    websiteUrl: WHITE_LABEL_WEBSITE_URL,
},
```

Never write the key or the URL inline in these files; keep one definition.

What the plugin does with them (full reference:
`chats-front/app/src/plugin/CONFIG.md`, sections `whiteLabelKey` and
`theme`):

- `whiteLabelKey` makes the plugin load the partner
  (`GET chats/v1/whitelabel/{key}`). Once the partner is found, its name,
  contact card and intro texts appear on the no-access screen, its logo and
  website replace EasyBusy's in the header and menus, and "Powered by" shows
  the partner instead of EasyBusy. A wrong or unknown key silently keeps the
  EasyBusy branding: check it in the browser.
- `theme.websiteUrl` is where the brand logo links to. The partner's own
  `websiteUrl` from the backend wins when set; this value is the fallback.
- `theme` also accepts `logoUrl`, `fontFamily` and `colors` if the partner
  wants them.

## 3. Replace the brand in user-visible text

Replace "EasyBusy" (and any "Easy Busy") with the partner name **only where
a user or admin can see it in Odoo**:

| Where | What |
|---|---|
| `easy_busy_chats/__manifest__.py`, `easy_busy_chats_crm/__manifest__.py` | `name`, `summary`, `description`; set `author` to the partner name |
| `easy_busy_chats/views/res_config_settings_views.xml` | `<app data-string=... string=...>` (Settings section title) |
| `easy_busy_chats/models/res_company.py` | `help=` of the Client ID / Client Secret fields |
| `easy_busy_chats/models/easy_busy_chats.py`, `easy_busy_chat_link.py` | `_description` |
| `easy_busy_chats/static/src/core/web/settings_messages.js` | every `_t(...)` string (setup error messages) |
| `easy_busy_chats_crm/models/easy_busy_create_opportunity.py` | `_description`, the `string=` of the chat link field, `_("... Opportunity")`, `_("Created from ... chat")` |

Find the rest with:

```bash
grep -rn -i -e "easybusy" -e "easy busy" 19.0-<partner>-whitelabel --exclude-dir=__pycache__
```

**Do not change** (they are code, not text, and changing them breaks
installs, upgrades or the plugin):

- module folder names `easy_busy_chats`, `easy_busy_chats_crm`, model names
  (`easy.busy.*`), XML ids, field names, group ids, CSS classes;
- class names (`EasyBusyChats`, ...), `window.EasyBusyChats`
  (the plugin's own global), log messages, comments, docstrings;
- the API and plugin URLs in `models/easy_busy_chats.py`
  (`api.easy-busy.cloud`, `chats.easy-busy.cloud`): the module talks to the
  EasyBusy backend whatever the brand.

### Translations

Every changed text is a translation key. Update `i18n/*.pot` and every
`i18n/<lang>.po` (`uk`, `ru`, `pl`, `es`) of both modules: replace the
brand in `msgid` **and** `msgstr` the same way (a plain text replacement of
the word works, since the word is never split across lines). Then verify
against a real export (step 6).

## 4. Remove and replace

- `static/description/` (both modules): delete everything except
  `icon.png`, including `index.html` and all images and GIFs. They show
  EasyBusy branding and links; without `index.html` Odoo shows the
  manifest description instead.
- Replace `static/description/icon.png` (both modules) with the partner's
  square icon. The same file is the app tile (`web_icon` in
  `views/easy_busy_chats_views.xml`) and the Settings logo.
- Manifest `website`: replace with the partner's site, or remove the key.
- Top level of the copy: rewrite `README.md` for the partner (the original
  is EasyBusy marketing, sales email, company name) or delete it. Delete
  `docs/` (internal notes, including this file). Keep `LICENSE` (LGPL-3
  requires it). Keep `.gitignore`.
- **Never delete `easy_busy_chats/views/easy_busy_chats_views.xml`.** It
  defines the Chats menu and the `easy_busy_chats.action_chats` client
  action. Without it the install fails (`FileNotFoundError`) and the
  contact links and `controllers/main.py` point at a missing action. It
  only references `icon.png`, so nothing in it needs rebranding.
- Make sure `'phone_validation'` is in `depends` of
  `easy_busy_chats/__manifest__.py` (`models/res_company.py` imports it).
- Remove `__pycache__` folders before handing over.

## 5. Keep in sync with this folder

The copy is this module plus the changes above. When this module changes,
port the change to the copy and re-apply the white-label edits. To see
exactly what makes the copy different:

```bash
diff -r 19.0/easy_busy_chats 19.0-<partner>-whitelabel/easy_busy_chats -x __pycache__ -x i18n -x description
```

The output should only show the edits from steps 2 to 4.

## 6. Test a fresh install

Install the copy into a throwaway database, the way the client will. The
local setup uses the `ebodoo-db` Postgres container on the `ebodoo` network
(see `odoo/LOCAL_RUN.md` if present). Mount the folder read-only so Odoo
leaves no `__pycache__` behind:

```bash
cd odoo
docker run -d --name ebodoo-wl-test --network ebodoo -p 127.0.0.1:8930:8069 \
  -e HOST=ebodoo-db -e USER=odoo -e PASSWORD=odoo \
  -v "$PWD/19.0-<partner>-whitelabel":/mnt/extra-addons:ro \
  odoo:19.0 -- -d ebwl_test --db-filter='^ebwl_test$'
docker exec ebodoo-wl-test odoo -d ebwl_test -i easy_busy_chats,easy_busy_chats_crm \
  --without-demo=all --stop-after-init \
  --db_host=ebodoo-db --db_user=odoo --db_password=odoo --http-port=8070
docker restart ebodoo-wl-test
```

Check translations match the code by exporting the template and comparing
its `msgid`s with the copy's `i18n/easy_busy_chats.pot` (same for the CRM
module):

```bash
# Odoo 19+: "i18n export" reads the connection only from a config file.
docker exec -u root ebodoo-wl-test sh -c "cp /etc/odoo/odoo.conf /tmp/c.conf && \
  printf 'db_host = ebodoo-db\ndb_user = odoo\ndb_password = odoo\n' >> /tmp/c.conf && chmod 644 /tmp/c.conf"
docker exec ebodoo-wl-test odoo i18n export -c /tmp/c.conf -d ebwl_test -l pot \
  -o /tmp/easy_busy_chats.pot easy_busy_chats
docker cp ebodoo-wl-test:/tmp/easy_busy_chats.pot ./exported.pot
```

Then in the browser at http://127.0.0.1:8930 (`admin` / `admin`):

- **Chats** is in the app menu;
- the Chats page shows "<partner> Chats is not configured" with
  **Open Settings**, and the button opens Settings > <partner> Chats with
  Client ID / Client Secret;
- a contact has the **Chats** tab with **New Chat**;
- no errors in the browser console;
- with real keys: the plugin shows the partner's branding, not EasyBusy's.

Clean up:

```bash
docker rm -f ebodoo-wl-test && docker exec ebodoo-db dropdb -U odoo ebwl_test
```

## 7. Package

Commit the copy, then build the archive from git, so only tracked files are
included (no `__pycache__`, no local files):

```bash
git archive --format=zip -o <partner>-odoo19.zip HEAD:odoo/19.0-<partner>-whitelabel
```

Tell the client's IT that the Odoo server needs outgoing HTTPS to
`api.easy-busy.cloud` and users' browsers need `chats.easy-busy.cloud`.

## Checklist

- [ ] Plain copy committed before any change
- [ ] `WHITE_LABEL_KEY` and `WHITE_LABEL_WEBSITE_URL` defined once in `chats_plugin.js`
- [ ] Both mount calls pass `whiteLabelKey` and `theme.websiteUrl`
- [ ] No "EasyBusy" left in user-visible text (manifests, views, field help, `_description`, `_t`/`_` strings)
- [ ] Technical names, URLs, logs and comments untouched
- [ ] `.pot` and all `.po` files updated; export matches; no empty translations
- [ ] `static/description/` holds only the partner's square `icon.png`
- [ ] `views/easy_busy_chats_views.xml` present
- [ ] `phone_validation` in `depends`
- [ ] README rewritten or removed, `docs/` removed, `LICENSE` kept
- [ ] Fresh install and browser checks pass
- [ ] Packaged with `git archive`
