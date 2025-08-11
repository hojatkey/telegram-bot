from flask import Flask, render_template
from threading import Thread
import os

app = Flask(__name__)

@app.route('/')
def index():

  # آدرس development رایگان
  replit_url = 'https://workspace.elyashojat3.replit.dev'
  return f"Alive! Replit Project URL: {replit_url}"

def run():
  app.run(host='0.0.0.0', port=8080)

def stay_alive():
  t = Thread(target=run)
  t.start()


stay_alive()