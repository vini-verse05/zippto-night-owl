# AI judgment

## Where AI helped

I used Claude to plan the workflow and to draft the SQL, Python, dashboard and memo.

## How the work was checked

- The cleaning script stops if a city is unmapped, duplicate copies disagree, a refund has no delivered parent, or a refund exceeds its order.
- The unit economics script reconciles order counts and total store cost.
- The dashboard night figures should match the SQL answers (Rs 475.08 AOV, Rs -21.52 margin, 85.72% repeat rate).
- My own manual checks: [ADD what you checked, how, and the result]

## Where AI was wrong

The first roadmap Claude gave used file names (for example `build.py` and `cleaning.sql`) that did not match the code it wrote later (`01_profile.py`, `02_cleaning.sql`). I built my folders from it, with data files outside `data/raw/` where the scripts look. This came to light when I shared a screenshot of my folders, and the fix was to move the files and use the numbered names.
