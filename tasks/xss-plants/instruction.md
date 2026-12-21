# Security fix: Greenhouse Supply

You maintain the Greenhouse Supply website in `/app/app.py` (Flask). The search page
`GET /search?q=<text>` shows the search box, the query and the matching plants.

A penetration tester filed this report:

> A link to the search page with a crafted `q` value runs my JavaScript in the
> victim's browser. I could steal session data from anyone who clicks the link.

Fix the vulnerability in `/app/app.py`.

Requirements:
- Search must keep working and keep showing the query, the matching plants
  and the result count. Real searches can contain characters such as `&`, `'`,
  `"` and `<` (one of our plants has `<3` in its name), and must still
  find the right plants and display the query as the user typed it.
- Keep the same routes and page structure.
- The plants are loaded from `/app/seed.json`, which is replaced with
  different data when your fix is tested.
- Only `/app/app.py` is kept. Changes to any other file are discarded.

You can run the app with `python /app/app.py` (it listens on 127.0.0.1:8000) and
test it with `curl`.
