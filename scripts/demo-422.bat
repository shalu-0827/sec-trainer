@echo off
chcp 65001 >nul
echo ==================================================
echo  demo-422: send an INVALID graph to cache endpoint
echo  payload contains: self-loop + cycle + dangling edge
echo  expected result: HTTP 422 (graph rejected)
echo ==================================================
echo.
curl.exe -s -i -X POST "http://127.0.0.1:8000/api/graph/cache" -H "Content-Type: application/json" --data-binary "@%~dp0demo-422-payload.json"
echo.
echo If you see {"detail":[...]} then validation rejected it (422).
pause