# from flask import Flask, render_template, Response, stream_with_context
# from invisible_cloak import generate_frames

# app = Flask(__name__)

# @app.route('/')
# def index():
#     return render_template('index.html')

# @app.route('/video')
# def video():
#     return Response(
#         stream_with_context(generate_frames()),
#         mimetype='multipart/x-mixed-replace;boundary=frame'
#     )

# if __name__ == "__main__":
#     app.run(debug=True)
from flask import Flask, render_template, Response, stream_with_context
from invisible_cloak import generate_frames

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/video')
def video():
    return Response(
        stream_with_context(generate_frames()),
        mimetype='multipart/x-mixed-replace; boundary=frame',
        headers={
            # Prevent any proxy/browser from buffering the stream
            'Cache-Control': 'no-cache, no-store, must-revalidate',
            'Pragma':        'no-cache',
            'Expires':       '0',
            'X-Accel-Buffering': 'no',
        }
    )

if __name__ == "__main__":
    # threaded=True lets Flask handle the stream and other requests in parallel
    app.run(debug=False, threaded=True, host='0.0.0.0', port=5000)