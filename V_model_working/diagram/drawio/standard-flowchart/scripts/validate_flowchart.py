#!/usr/bin/env python3
"""Structural lint for uncompressed draw.io XML (STD-FLOWCHART-01 v1.3). Python 3, stdlib only.

--kind flowchart (mặc định) áp mọi quy tắc; block, sequence, state bỏ quy tắc logic Start/End/cổng vào ra."""
import argparse, collections, re, sys, xml.etree.ElementTree as ET
from html import unescape

# v1.2: 4 nền nhạt; chữ trong khối in đậm, màu đậm đi cặp với nền; viền và đường nối đen.
FILLS = {'#DAE8FC':'xanh dương','#D5E8D4':'xanh lá','#FFE6CC':'cam','#FFF2CC':'vàng'}
FONT_OF = {'#DAE8FC':'#1F4E79','#D5E8D4':'#1E5631','#FFE6CC':'#A04000','#FFF2CC':'#7F6000'}
BLACK = '#000000'
# Màu nền cho phép theo vai trò (bảng 5.2); ngoài danh sách là cảnh báo.
ROLE_FILLS = {'start':{'#DAE8FC'}, 'end':{'#DAE8FC','#D5E8D4','#FFE6CC','#FFF2CC'}, 'decision':{'#DAE8FC','#FFE6CC','#FFF2CC'}}
TYPES = {'start','end','process','decision','data','subprocess','onpage','offpage','note','swimlane',
         'block','state','initial','participant','frame','group','activation'}
KINDS = ('flowchart','block','sequence','state')
# Khối không mang chữ nghiệp vụ: chỉ kiểm viền.
CONTAINERS = {'frame','group','initial','activation'}

def styles(s):
    return dict(x.split('=',1) if '=' in x else (x,'1') for x in s.split(';') if x)

def label(s):
    return unescape(re.sub(r'<[^>]*>', '', re.sub(r'<br\s*/?>','\n',s,flags=re.I))).strip()

def infer(st, text):
    sh=st.get('shape',''); low=text.casefold()
    if sh=='umlLifeline': return 'participant'
    if sh=='umlFrame': return 'frame'
    if sh=='swimlane' or 'swimlane' in st: return 'swimlane'
    if sh in ('note','note2') or 'text' in st: return 'note'
    if sh=='ellipse' or 'ellipse' in st:
        if re.match(r'^(start|bắt đầu)(\b|$)',low): return 'start'
        if re.match(r'^(end|kết thúc)(\b|$)',low): return 'end'
        return 'onpage'
    if sh=='rhombus' or 'rhombus' in st: return 'decision'
    return {'rectangle':'process','':'process','process':'subprocess','process2':'subprocess','parallelogram':'data','offPageConnector':'offpage'}.get(sh,'unknown')

def check(path, kind='flowchart'):
    root=ET.parse(path).getroot()
    models=[root] if root.tag=='mxGraphModel' else root.findall('./diagram/mxGraphModel')
    if not models or (root.tag=='mxfile' and len(models)!=len(root.findall('diagram'))): raise ValueError('Chỉ hỗ trợ XML draw.io không nén; hãy lưu/export XML không nén.')
    errors=[]; warnings=[]; manual=[]
    def err(m): errors.append(m)
    def warn(m): warnings.append(m)
    nodes={}; edges=[]; pairs=collections.defaultdict(list)
    for page, model in enumerate(models,1):
        r=model.find('root')
        if r is None: raise ValueError(f'Trang {page}: thiếu root')
        ids=set(); colors=set(); fonts=set(); sizes=collections.defaultdict(set); dims=collections.defaultdict(set)
        try: pw,ph=float(model.get('pageWidth','827')),float(model.get('pageHeight','1169'))
        except ValueError: pw,ph=827,1169; warn(f'Trang {page}: kích thước trang không đọc được')
        for item in r:
            c=item if item.tag=='mxCell' else item.find('mxCell')
            if c is None: continue
            id=item.get('id') or c.get('id'); where=f'Trang {page}, {id}'
            if not id: err(f'Trang {page}: cell thiếu id'); continue
            if id in ids: err(f'{where}: id trùng')
            ids.add(id)
            st=styles(c.get('style','')); text=label(item.get('label',c.get('value','')))
            if c.get('edge')=='1':
                if st.get('edgeStyle')!='orthogonalEdgeStyle' or st.get('curved','0')!='0' or st.get('rounded','0')!='0': err(f'{where}: edge không đúng orthogonal góc vuông')
                if st.get('endArrow') in (None,'none',''): err(f'{where}: thiếu mũi tên đích tường minh')
                if st.get('startArrow','none')!='none': warn(f'{where}: mũi tên hai đầu, kiểm tra hướng')
                if st.get('jumpStyle')!='arc': warn(f'{where}: chưa bật Line Jump arc, kiểm tra nếu có giao cắt')
                if st.get('strokeColor','').upper()!=BLACK: err(f'{where}: đường nối phải màu đen {BLACK}')
                if text:
                    if st.get('labelBackgroundColor','').lower()!='none': err(f'{where}: nhãn đường nối phải labelBackgroundColor=none')
                    va,al=st.get('verticalAlign'),st.get('align')
                    def sp(k):
                        try: return float(st.get(k,'0'))
                        except ValueError: return 0
                    if va in ('top','bottom'):
                        if sp('spacingBottom' if va=='bottom' else 'spacingTop')<6: err(f'{where}: nhãn dính sát đường; spacing{"Bottom" if va=="bottom" else "Top"} tối thiểu 6')
                    elif al in ('left','right'):
                        if sp('spacingLeft' if al=='left' else 'spacingRight')<8: err(f'{where}: nhãn dính sát đường; spacing{"Left" if al=="left" else "Right"} tối thiểu 8')
                    else:
                        err(f'{where}: nhãn nằm đè lên đường; đặt cạnh đường (align=left hoặc verticalAlign=bottom)')
                edges.append(((page,c.get('source')),(page,c.get('target')),text,where)); continue
            if c.get('vertex')!='1': continue
            typ=item.get('flowType') or c.get('flowType') or infer(st,text)
            if typ not in TYPES: err(f'{where}: loại ký hiệu không được hỗ trợ: {typ}'); continue
            if typ in ('note','swimlane'): continue
            if typ in CONTAINERS:
                if typ!='initial' and st.get('strokeColor','').upper()!=BLACK: err(f'{where}: viền phải màu đen {BLACK}')
                # Khung nhóm và khung alt không phải bước của luồng; chấm đầu/activation có thể là đầu mút cạnh.
                if typ in ('initial','activation'): nodes[(page,id)]=(typ,text)
                continue
            inf=infer(st,text)
            if inf!=typ and not (typ in ('start','end','onpage') and inf in ('start','end','onpage')) and not (typ in ('block','state') and inf=='process'): err(f'{where}: hình không khớp flowType {typ}')
            if typ in ('process','subprocess','block','state') and st.get('rounded','0')!='1': err(f'{where}: khối chữ nhật phải bo góc tròn (rounded=1)')
            nodes[(page,id)]=(typ,text)
            if not text: err(f'{where}: thiếu nhãn')
            if len(text.splitlines())>2: err(f'{where}: nhãn có hơn 2 dòng tường minh')
            if typ=='decision' and not text.endswith('?'): warn(f'{where}: Decision chưa kết thúc bằng dấu hỏi')
            if typ=='start' and not re.match(r'^(start|bắt đầu)(\b|$)',text.casefold()): warn(f'{where}: nhãn Start cần nhận biết rõ')
            if typ=='end' and not re.match(r'^(end|kết thúc)(\b|$)',text.casefold()): warn(f'{where}: nhãn End cần nhận biết rõ')
            if st.get('shadow','0')!='0' or st.get('glass','0')!='0' or st.get('gradientColor','none')!='none': err(f'{where}: có hiệu ứng trang trí')
            fill,stroke=st.get('fillColor','').upper(),st.get('strokeColor','').upper()
            if fill not in FILLS: err(f'{where}: màu nền {fill or "(trống)"} ngoài bảng chuẩn')
            else: colors.add(fill)
            if stroke!=BLACK: err(f'{where}: viền phải màu đen {BLACK}')
            if typ in ROLE_FILLS and fill in FILLS and fill not in ROLE_FILLS[typ]: warn(f'{where}: màu nền {FILLS[fill]} không đúng vai trò {typ} (bảng 5.2)')
            if fill in FONT_OF and st.get('fontColor','').upper()!=FONT_OF[fill]: err(f'{where}: chữ trên nền {FILLS[fill]} phải màu {FONT_OF[fill]}')
            try: bold=int(st.get('fontStyle','0'))&1
            except ValueError: bold=0
            if not bold: err(f'{where}: chữ trong khối phải in đậm (fontStyle=1)')
            fonts.add(st.get('fontFamily','(default)')); sizes[typ].add(st.get('fontSize','(default)'))
            geo=c.find('mxGeometry')
            if geo is None: err(f'{where}: thiếu geometry')
            else:
                try:
                    x,y,w,h=[float(geo.get(k,'0')) for k in ('x','y','width','height')]
                    if min(w,h)<=0: err(f'{where}: kích thước không hợp lệ')
                    dims[typ].add((w,h))
                    if typ=='onpage' and w!=h: err(f'{where}: connector phải hình tròn')
                    if c.get('parent')=='1' and (x<0 or y<0 or x+w>pw or y+h>ph): warn(f'{where}: vượt kích thước trang khai báo; kiểm tra A4/màn hình')
                except ValueError: err(f'{where}: geometry không hợp lệ')
            if typ in ('onpage','offpage'):
                role=item.get('connectorRole') or c.get('connectorRole')
                link=item.get('linkId') or c.get('linkId')
                if typ=='onpage': link=text; key=('onpage',page,link)
                else: key=('offpage',link)
                if not link or role not in ('send','receive'): err(f'{where}: connector thiếu link/role hợp lệ; bổ sung metadata')
                else: pairs[key].append(((page,id),role,fill))
        if len(colors)>4: err(f'Trang {page}: hơn 4 màu chủ đạo')
        if len(fonts)>1: err(f'Trang {page}: font node không đồng nhất')
        for typ,s in sizes.items():
            if len(s)>1: err(f'Trang {page}: fontSize không đồng nhất cho {typ}')
        for typ,s in dims.items():
            if len(s)>1: warn(f'Trang {page}: kích thước khác nhau cho {typ}; kiểm tra cùng cấp')
    out=collections.defaultdict(list); inc=collections.defaultdict(list); branch=collections.defaultdict(list)
    for a,b,l,w in edges:
        if a not in nodes or b not in nodes: err(f'{w}: source/target nghiệp vụ thiếu hoặc không hợp lệ'); continue
        out[a].append(b); inc[b].append(a); branch[a].append(l)
    for k,p in pairs.items():
        if len(p)!=2 or sorted(role for _,role,_ in p)!=['receive','send']: err(f'Connector {k}: cần đúng một send và một receive'); continue
        a=next(n for n,r,_ in p if r=='send'); b=next(n for n,r,_ in p if r=='receive')
        if len({f for _,_,f in p})!=1: warn(f'Connector {k}: hai đầu cặp khác màu nền')
        if k[0]=='offpage' and a[0]==b[0]: err(f'Connector {k}: offpage phải nối trang khác')
        out[a].append(b); inc[b].append(a)
    if kind!='flowchart':
        manual.extend(['Đối chiếu nội dung hình với spec; kiểm nhãn thông điệp/giao tiếp nằm cạnh đường, cách tối thiểu 6–8 px.', 'Render và xem trong tài liệu ở cỡ thật: chữ đọc được, không chồng lấn, màu theo vai trò, in đen trắng.'])
        return errors,warnings,manual
    starts=[n for n,(t,l) in nodes.items() if t=='start']; ends=[n for n,(t,l) in nodes.items() if t=='end']
    if len(starts)!=1: err(f'Cần đúng 1 Start, hiện có {len(starts)}')
    if not ends: err('Thiếu End')
    for n,(t,l) in nodes.items():
        i,o=len(inc[n]),len(out[n]); w=f'Trang {n[0]}, {n[1]} ({l})'
        if t=='start' and (i!=0 or o!=1): err(f'{w}: Start cần 0 vào/1 ra')
        elif t=='end' and (i<1 or o!=0): err(f'{w}: End cần ít nhất 1 vào/0 ra')
        elif t=='process' and (i!=1 or o!=1): err(f'{w}: Process cần 1 vào/1 ra, hiện {i}/{o}')
        elif t=='decision':
            if i!=1 or o<2: err(f'{w}: Decision cần 1 vào/ít nhất 2 ra')
            labs=[s.casefold().strip() for s in branch[n]]
            if '' in labs or len(set(labs))!=len(labs): err(f'{w}: thiếu hoặc trùng nhãn nhánh')
        elif t not in ('start','end','process','decision') and (not i or not o): err(f'{w}: thiếu đường vào/ra')
    def walk(seeds, graph):
        seen=set(seeds); q=list(seeds)
        while q:
            for v in graph[q.pop()]:
                if v not in seen: seen.add(v); q.append(v)
        return seen
    accessible=walk(starts,out); terminable=walk(ends,inc)
    for n in nodes:
        if n not in accessible: err(f'{n}: không thể truy cập từ Start')
        if n not in terminable: err(f'{n}: không có đường dẫn tới End (kiểm tra vòng lặp)')
    manual.extend(['Đối chiếu logic nghiệp vụ, tính đầy đủ và loại trừ nhau của nhánh, câu chữ động từ + danh từ.', 'Render để kiểm tra đường đi, giao cắt/Line Jump, nhãn nhánh nằm cạnh đường không che mũi tên, nhãn node <=2 dòng, góc bo, căn chỉnh, khoảng cách, lề, A4, màu theo vai trò, in đen trắng.', 'Kiểm tra trang đích connector, swimlane/ghi chú và nghiệm thu người mới hiểu >80%.'])
    return errors,warnings,manual

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('file'); p.add_argument('--kind',choices=KINDS,default='flowchart'); args=p.parse_args()
    try: errors,warnings,manual=check(args.file,args.kind)
    except (OSError,ET.ParseError,ValueError) as e: print(f'UNVERIFIED: {e}'); return 2
    for x in errors: print('ERROR:',x)
    for x in warnings: print('WARN:',x)
    for x in manual: print('MANUAL:',x)
    print(f'{"FAIL" if errors else "PASS (structural checks only)"}: {len(errors)} error(s), {len(warnings)} warning(s).')
    return int(bool(errors))
if __name__=='__main__': sys.exit(main())
