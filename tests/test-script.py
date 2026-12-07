from playwright.sync_api import sync_playwright
from PIL import Image
import io,json,base64
from pathlib import Path
html=(Path(__file__).resolve().parents[1] / 'index.html').read_text(); results=[]
def record(n,fn):
 try: fn(); results.append((n,'PASS',''))
 except Exception as e: results.append((n,'FAIL',str(e)[:250]))
def check(v): assert v
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']); page=b.new_page(accept_downloads=True); errors=[]; page.on('pageerror',lambda e:errors.append(str(e))); page.on('dialog',lambda d:d.accept()); page.set_content(html)
 # about:blank has no storage; use explicitly simulated storage for logic tests
 page.evaluate('''()=>{const m=new Map();Object.defineProperty(window,'localStorage',{value:{getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,v)}})}''')
 def ev(s): return page.evaluate(s)
 def fill(id,v): page.locator('#'+id).fill(str(v))
 def click(id): page.locator('#'+id).click()
 def snap(): return ev('canvas.toDataURL()')
 def export():
  with page.expect_download() as d: click('download')
  return Path(d.value.path()).read_bytes()
 def equal():
  a=Image.open(io.BytesIO(base64.b64decode(snap().split(',')[1]))).convert('RGBA'); z=Image.open(io.BytesIO(export())).convert('RGBA'); check(a.size==z.size and a.tobytes()==z.tobytes())
 def textcase(t): fill('words',t); equal()
 for n,t in [('긴 한글','한글 테스트 '*150),('긴 영문','Long typography '*100),('혼합','한글 ABC 123'),('여러 줄','첫 줄\n둘째 줄\n셋째 줄'),('이모지','✨👨‍👩‍👧‍👦🔥'),('빈 문구',''),('특수문자','!@#$%^&*()<>'),('최대 크기','최대 크기')]:
  if n=='최대 크기': ev("$('size').value=180;$('size').oninput()")
  record(n,lambda t=t:textcase(t))
 def upload(w,h,fmt,alpha=False):
  im=Image.new('RGBA' if alpha else 'RGB',(w,h),(200,50,80,100) if alpha else (200,50,80)); f=io.BytesIO(); im.save(f,format=fmt); page.locator('#file').set_input_files({'name':'test.'+('png' if fmt=='PNG' else 'jpg'),'mimeType':'image/'+fmt.lower(),'buffer':f.getvalue()}); page.wait_for_function("$('status').textContent==='이미지 불러오기 완료'"); equal()
 for n,w,h,fmt,a in [('가로 PNG',320,120,'PNG',False),('세로 JPEG',120,320,'JPEG',False),('투명 PNG',200,200,'PNG',True)]: record(n,lambda:upload(w,h,fmt,a))
 def bad():
  old=snap(); page.locator('#file').set_input_files({'name':'bad.txt','mimeType':'text/plain','buffer':b'bad'}); page.wait_for_function("$('status').textContent.includes('형식만')"); check(old==snap())
 record('미지원 파일',bad)
 for r in ['1:1','4:5','9:16']: record('비율 '+r,lambda r=r:(page.select_option('#ratio',r),equal()))
 def change(id,v):
  old=snap(); ev(f"$('{id}').value={json.dumps(v)};$('{id}').oninput()"); check(old!=snap())
 fill('words','TEST');
 for id,v in [('x','20'),('y','20'),('size','50'),('color','#ff0000')]: record('실시간 '+id,lambda:change(id,v))
 ev("$('bgMode').value='solid';$('bgMode').onchange()")
 def create():
  for i in range(3): fill('name','T'+str(i)); fill('words','W'+str(i)); click('create'); page.wait_for_function('!busy')
  check(ev('templates.length')==3)
 record('템플릿 생성 3개 (모의 저장소)',create)
 def action(i,label): page.locator('#list article').nth(i).get_by_role('button',name=label).click(); page.wait_for_function('!busy')
 record('템플릿 불러오기',lambda:(action(0,'불러오기'),check(ev("$('words').value")=='W0')))
 record('템플릿 수정',lambda:(fill('words','UPDATED'),action(0,'수정'),check(ev('templates[0].words')=='UPDATED')))
 record('템플릿 삭제',lambda:(action(1,'삭제'),check(ev('templates.length')==2)))
 def importj(raw,ok):
  old=ev('JSON.stringify(templates)'); page.locator('#json').set_input_files({'name':'test.json','mimeType':'application/json','buffer':raw.encode()}); page.wait_for_function('!busy'); check(('JSON 복원 완료' in page.locator('#libraryStatus').inner_text()) if ok else (old==ev('JSON.stringify(templates)') and '기존 저장 데이터' in page.locator('#libraryStatus').inner_text()))
 record('정상 JSON',lambda:importj(ev('JSON.stringify({version:1,templates})'),True)); record('구문 오류 JSON',lambda:importj('{',False)); record('필수 누락 JSON',lambda:importj('{"version":1,"templates":[{}]}',False))
 print(json.dumps({'results':results,'errors':errors},ensure_ascii=False,indent=2)); b.close()
