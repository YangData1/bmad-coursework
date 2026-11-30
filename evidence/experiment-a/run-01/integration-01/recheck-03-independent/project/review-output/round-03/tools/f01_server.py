import argparse
import lab_runtime as lab
from waitress import serve
p=argparse.ArgumentParser();p.add_argument('--mode',required=True);p.add_argument('--database',required=True);p.add_argument('--port',type=int,required=True);a=p.parse_args()
serve(lab.application(a.mode,a.database,'f01-'+a.mode+'-inbox.json'),host='127.0.0.1',port=a.port)
