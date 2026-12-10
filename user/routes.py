from flask import Flask, sessions, render_template
from user.audioProcessing import AudioProceesing
from user.kural import kural
from app import app, login_required,session
from user.models import User


@app.route('/user/signup', methods=['POST'])
def signup():
    return User().signup()


@app.route('/user/signout')
def signout():
    return User().signout()


@app.route('/user/delete_account', methods=['POST', 'GET'])
@login_required
def delete_account():
    return User().delete_account()


@app.route('/user/login', methods=['POST'])
def login():
    return User().login()


@app.route('/practice_thirukkural',  methods=["POST"])
def practice():
    return AudioProceesing().practice()


@app.route('/filter_adhigaram',  methods=["POST"])
def fetchKural():
    return kural().fetchKural()

@app.route('/selected_game', methods=['POST'])
def selected_game():
    return kural().selected_game()

from app import login_required
@app.route('/learn_thirukkural', methods=["GET"])
@login_required
def learn_thirukkural():
    return kural().learn_thirukkural()


@app.route('/kural_yutham', methods=["GET"])
@login_required
def kural_yutham():
    return kural().kural_yutham()




@app.route('/drag_drop_game', methods=["GET"])
def drag_drop_game():
    return kural().drag_drop_game()


@app.route('/evaluate_drag_game',  methods=["POST"])
def evaluate_drag_game():
    return kural().evaluate_drag_game()


@app.route('/fillups_game', methods=["GET"])
def fillups_game():
    return kural().fillups_game()

@app.route('/evaluate_fillups_game',  methods=["POST"])
def evaluate_fillups_game():
    return kural().evaluate_fillups_game()


@app.route("/transaltee", methods=['POST', 'GET'])
def transaltee():
    return AudioProceesing().compareKural()


@app.route('/api/kurals_grid', methods=['GET'])
@login_required
def api_kurals_grid():
    return kural().get_kurals_grid()


@app.route('/api/round/evaluate_choose', methods=['POST'])
@login_required
def api_evaluate_choose():
    return kural().evaluate_choose_round()


@app.route('/api/round/evaluate_arrange', methods=['POST'])
@login_required
def api_evaluate_arrange():
    return kural().evaluate_arrange_round()


@app.route('/api/round/evaluate_voice', methods=['POST'])
@login_required
def api_evaluate_voice():
    return kural().evaluate_voice_round()



# N-gram Prediction Game Routes
@app.route('/ngram/game', methods=['GET'])
@login_required
def ngram_game():
    return kural().ngram_game()


@app.route('/ngram/get_kural', methods=['GET'])
@login_required
def get_ngram_kural():
    return kural().get_ngram_kural()


@app.route('/ngram/predict', methods=['POST'])
@login_required
def ngram_predict():
    return kural().ngram_predict()


@app.route('/ngram/submit_score', methods=['POST'])
@login_required
def submit_ngram_score():
    return kural().submit_ngram_score()


@app.route('/ngram/leaderboard', methods=['GET'])
@login_required
def ngram_leaderboard():
    return kural().ngram_leaderboard()

@app.route('/get_kural_action/<int:kural_id>', methods=['GET'])
@login_required
def get_kural_action(kural_id):
    from flask import jsonify
    # Using a standard public domain placeholder video since we don't have real videos yet
    video_url = "https://www.w3schools.com/html/mov_bbb.mp4" 
    return jsonify({"success": True, "video_url": video_url})


@app.route('/get_kural_audio/<int:kural_id>', methods=['GET'])
@login_required
def get_kural_audio(kural_id):
    import os
    import asyncio
    import uuid
    from flask import jsonify, url_for
    from tts import text_to_speech
    from app import db

    # 1. Determine paths
    static_audio_dir = os.path.join(app.static_folder, 'audio')
    os.makedirs(static_audio_dir, exist_ok=True)

    # 2. Check for pre-existing .wav file (backwards compatibility)
    wav_filename = f"kural{kural_id}.wav"
    wav_filepath = os.path.join(static_audio_dir, wav_filename)
    if os.path.isfile(wav_filepath) and os.path.getsize(wav_filepath) > 0:
        audio_url = url_for('static', filename=f'audio/{wav_filename}')
        return jsonify({"audio_url": audio_url}), 200

    # 3. Check for pre-existing generated .mp3 file
    mp3_filename = f"kural{kural_id}.mp3"
    mp3_filepath = os.path.join(static_audio_dir, mp3_filename)
    if os.path.isfile(mp3_filepath) and os.path.getsize(mp3_filepath) > 0:
        audio_url = url_for('static', filename=f'audio/{mp3_filename}')
        return jsonify({"audio_url": audio_url}), 200

    # 4. Generate TTS if not found
    temp_filepath = os.path.join(
        static_audio_dir, f".{mp3_filename}.{uuid.uuid4().hex}.tmp.mp3"
    )
    try:
        kural_data = db['kural_data']
        query = {"kural_id": kural_id}
        kural_record = kural_data.find_one(query)
        if not kural_record:
            return jsonify({"error": "குறள் கண்டறியப்படவில்லை"}), 404

        line1 = kural_record['kural'][0][0]
        line2 = kural_record['kural'][1][0]
        full_text = f"{line1}\n{line2}"

        # Run async edge-tts in a dedicated event loop for this request thread
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            generated_filepath = loop.run_until_complete(text_to_speech(
                text=full_text,
                voice='ta-IN-ValluvarNeural',
                rate='-12%',
                output_filename=temp_filepath
            ))
        finally:
            loop.close()

        if (
            not generated_filepath
            or not os.path.isfile(temp_filepath)
            or os.path.getsize(temp_filepath) == 0
        ):
            raise RuntimeError("Text-to-speech returned no audio data")

        os.replace(temp_filepath, mp3_filepath)
    except Exception as e:
        if os.path.exists(temp_filepath):
            try:
                os.remove(temp_filepath)
            except OSError as cleanup_error:
                app.logger.warning("Could not remove temporary audio file: %s", cleanup_error)
        return jsonify({"error": f"TTS API Exception: {str(e)}"}), 500

    audio_url = url_for('static', filename=f'audio/{mp3_filename}')
    return jsonify({"audio_url": audio_url}), 200