#!/usr/bin/env python3
import argparse
from loglens.http_api import serve
def main():
    p=argparse.ArgumentParser(description="Run the local read-only LogLens API")
    p.add_argument("database"); p.add_argument("--host",default="127.0.0.1"); p.add_argument("--port",type=int,default=8770)
    a=p.parse_args(); serve(a.database,a.host,a.port)
if __name__=="__main__": main()
