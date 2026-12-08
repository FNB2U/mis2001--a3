FROM nginx:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY index.html app.js /usr/share/nginx/html/
# Inside Docker the API is same-origin (nginx proxies /api to the backend container)
RUN echo 'window.API_BASE = "";' > /usr/share/nginx/html/config.js

EXPOSE 80
