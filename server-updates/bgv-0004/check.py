"""WAKHAN — nudity check for video profile backgrounds.  Runs in its own venv (/opt/wakhan-nudenet/venv).
Usage: check.py <folder of jpg frames>  ->  one JSON line {ok, n, bad, max}.  Any exposed private part above the
threshold on any frame counts as bad; the app refuses the video then."""
import glob, json, sys

BAD = {'FEMALE_BREAST_EXPOSED', 'FEMALE_GENITALIA_EXPOSED', 'MALE_GENITALIA_EXPOSED', 'ANUS_EXPOSED', 'BUTTOCKS_EXPOSED'}
LIMIT = 0.40

def main():
    from nudenet import NudeDetector
    det = NudeDetector()
    files = sorted(glob.glob(sys.argv[1].rstrip('/') + '/*.jpg'))
    bad, top = 0, 0.0
    for f in files:
        for r in det.detect(f) or []:
            if r.get('class') in BAD:
                s = float(r.get('score') or 0)
                top = max(top, s)
                if s >= LIMIT:
                    bad += 1
    print(json.dumps({'ok': True, 'n': len(files), 'bad': bad, 'max': round(top, 3)}))

if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(json.dumps({'ok': False, 'err': str(e)[:200]}))
