all:
	dpkg-deb --build mpd-bt-autostart

git:
	git add .
	git commit -am ok
	git push origin debian

