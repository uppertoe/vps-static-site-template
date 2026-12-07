#!/usr/bin/env bash
# An SVG in static/ carries an event attribute; it is published as it is.
printf '%s\n' '<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"></svg>' > static/drawing.svg
