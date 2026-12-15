FROM nginx:1.28-alpine

COPY default.conf /etc/nginx/conf.d/default.conf
COPY proxy.conf /etc/nginx/proxy-params
COPY public/ /usr/share/nginx/html/
