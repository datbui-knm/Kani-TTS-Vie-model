# To run this code you need to install the following dependencies:
# pip install google-genai
import json
import random
import time

from dotenv import load_dotenv
import mimetypes
import os
import struct
from google import genai
from google.genai import types
load_dotenv()


# --- HÀM BỔ SUNG ĐỂ TÍNH TOÁN THỜI LƯỢNG ---
def calculate_audio_duration(data_size: int, sample_rate: int, bits_per_sample: int, num_channels: int) -> float:
    """Calculates the duration of the audio data in seconds."""
    # Byte Rate = SampleRate * BlockAlign
    # BlockAlign = NumChannels * (BitsPerSample / 8)
    # Total Bytes = Data Size
    # Time (seconds) = Data Size / Byte Rate
    bytes_per_sample = bits_per_sample / 8
    block_align = num_channels * bytes_per_sample
    byte_rate = sample_rate * block_align

    if byte_rate == 0:
        return 0.0

    duration = data_size / byte_rate
    return duration


def save_binary_file(file_name, data):
    f = open(file_name, "wb")
    f.write(data)
    f.close()
    print(f"File saved to to: {file_name}")


def generate(text, file_name):
    client = genai.Client(
        vertexai=False,
        # http_options=types.HttpOptions(api_version='v1alpha', timeout=10),
        api_key=os.environ.get("DAT_GEMINI_API_KEY"),
    )

    model = "gemini-2.5-flash-preview-tts"
    # model = 'gemini-2.5-flash-lite-preview-tts'
    contents = [
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(text=text),
            ],
        ),
    ]
    # my_instruction = types.Content(
    #     role="system",  # Role là system
    #     parts=[
    #         types.Part.from_text(text="Read aloud in a warm and friendly tone: sweet, gentle, easy to listen to"),
    #     ]
    # )
    generate_content_config = types.GenerateContentConfig(
        temperature=1,
        response_modalities=[
            "audio",
        ],
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(
                    voice_name="Leda"
                )
            )
        ),
        # system_instruction=my_instruction,
    )

    file_index = 0
    total_duration_sec = 0.0

    for chunk in client.models.generate_content_stream(
        model=model,
        contents=contents,
        config=generate_content_config,
    ):
        # print(chunk.usage_metadata)
        if (
            chunk.candidates is None
            or chunk.candidates[0].content is None
            or chunk.candidates[0].content.parts is None
        ):
            continue
        if chunk.candidates[0].content.parts[0].inline_data and chunk.candidates[0].content.parts[0].inline_data.data:
            # file_name = f"ENTER_FILE_NAME_{file_index}"
            file_index += 1
            inline_data = chunk.candidates[0].content.parts[0].inline_data
            data_buffer, duration = convert_to_wav(inline_data.data,
                                                   inline_data.mime_type)  # Đã thay đổi để nhận thêm duration

            total_duration_sec += duration

            file_extension = mimetypes.guess_extension(inline_data.mime_type)
            if file_extension is None:
                file_extension = ".wav"

            save_binary_file(f"{file_name}{file_extension}", data_buffer)
            # In thời lượng của chunk hiện tại
            print(f"Time for this chunk: {duration:.3f} seconds")
        else:
            print(chunk.text)
    # print(f"\n--- TỔNG KẾT ---")
    # print(f"Tổng thời lượng của audio được tạo: {total_duration_sec:.3f} giây.")
    return total_duration_sec

def convert_to_wav(audio_data: bytes, mime_type: str) -> tuple[bytes, float]:
    """Generates a WAV file header for the given audio data and parameters.

    Args:
        audio_data: The raw audio data as a bytes object.
        mime_type: Mime type of the audio data.

    Returns:
        A bytes object representing the WAV file header.
    """
    parameters = parse_audio_mime_type(mime_type)
    bits_per_sample = parameters["bits_per_sample"]
    sample_rate = parameters["rate"]
    num_channels = 1
    data_size = len(audio_data)
    bytes_per_sample = bits_per_sample // 8
    block_align = num_channels * bytes_per_sample
    byte_rate = sample_rate * block_align
    chunk_size = 36 + data_size  # 36 bytes for header fields before data chunk size

    # Tính thời lượng audio
    duration = calculate_audio_duration(data_size, sample_rate, bits_per_sample, num_channels)



    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",          # ChunkID
        chunk_size,       # ChunkSize (total file size - 8 bytes)
        b"WAVE",          # Format
        b"fmt ",          # Subchunk1ID
        16,               # Subchunk1Size (16 for PCM)
        1,                # AudioFormat (1 for PCM)
        num_channels,     # NumChannels
        sample_rate,      # SampleRate
        byte_rate,        # ByteRate
        block_align,      # BlockAlign
        bits_per_sample,  # BitsPerSample
        b"data",          # Subchunk2ID
        data_size         # Subchunk2Size (size of audio data)
    )
    return header + audio_data, duration

def parse_audio_mime_type(mime_type: str) -> dict[str, int | None]:
    """Parses bits per sample and rate from an audio MIME type string.

    Assumes bits per sample is encoded like "L16" and rate as "rate=xxxxx".

    Args:
        mime_type: The audio MIME type string (e.g., "audio/L16;rate=24000").

    Returns:
        A dictionary with "bits_per_sample" and "rate" keys. Values will be
        integers if found, otherwise None.
    """
    bits_per_sample = 16
    rate = 24000

    # Extract rate from parameters
    parts = mime_type.split(";")
    for param in parts: # Skip the main type part
        param = param.strip()
        if param.lower().startswith("rate="):
            try:
                rate_str = param.split("=", 1)[1]
                rate = int(rate_str)
            except (ValueError, IndexError):
                # Handle cases like "rate=" with no value or non-integer value
                pass # Keep rate as default
        elif param.startswith("audio/L"):
            try:
                bits_per_sample = int(param.split("L", 1)[1])
            except (ValueError, IndexError):
                pass # Keep bits_per_sample as default if conversion fails

    return {"bits_per_sample": bits_per_sample, "rate": rate}


if __name__ == "__main__":
    folder = "data/agent_output"
    all_ai_texts = []
    index_stop = 0
    for filename in os.listdir(folder):
        if filename.endswith(".txt"):
            file_name = filename[:-4]
            folder_gen_audio = f"data/audio/{file_name}"
            os.makedirs(folder_gen_audio, exist_ok=True)
            filepath = os.path.join(folder, filename)

            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    data = f.read()

                # Lấy conversation_log nếu có
                conv_log = data.split('\n\n')

                data = []
                for index, text in enumerate(conv_log):
                    file_audio = f"{folder_gen_audio}/{file_name}_{index}"
                    # time.sleep(random.randrange(60,65))
                    total_duration_sec = generate(
                        text= text,
                        file_name=file_audio)
                    data.append(
                        {
                            "text": text,
                            "index": index,
                            "file_audio": f'{file_audio}.wav',
                            "timestamp": total_duration_sec,
                        }
                    )
                file_name_json = f'{folder_gen_audio}/data_output.json'
                try:
                    with open(file_name_json, 'w', encoding='utf-8') as f:
                        # Sử dụng json.dump() để ghi đối tượng Python (data) vào file
                        # ensure_ascii=False: Đảm bảo ký tự tiếng Việt (Unicode) được lưu đúng
                        # indent=4: Giúp file JSON dễ đọc hơn bằng cách thụt lề 4 khoảng trắng
                        json.dump(data, f, ensure_ascii=False, indent=4)

                    print(f"✅ Đã tạo và lưu dữ liệu vào file json: {file_name_json} thành công.")

                except Exception as e:
                    print(f"❌ Đã xảy ra lỗi khi ghi file json: {e}")
            except Exception as e:
                print(f"Lỗi đọc file {filename}: {e}")

    # folder = "data/conversation_output"
    # all_ai_texts = []
    # index_stop = 0
    # for filename in os.listdir(folder):
    #     index_stop +=1
    #     if index_stop > 20:
    #         if filename.endswith(".json"):
    #             file_name = filename[:-5]
    #             folder_gen_audio = f"data/audio/{file_name}"
    #             os.makedirs(folder_gen_audio, exist_ok=True)
    #             filepath = os.path.join(folder, filename)
    #
    #             try:
    #
    #                 with open(filepath, "r", encoding="utf-8") as f:
    #                     data = json.load(f)
    #
    #                 # Lấy conversation_log nếu có
    #                 conv_log = data.get("conversation_log", [])
    #
    #                 data = []
    #                 for index, turn in enumerate(conv_log):
    #                     if turn.get("from") == "ai":
    #                         text = turn.get("value", "")
    #                         # print(f"---------------{index}-----------")
    #                         # print(text)
    #                         file_audio = f"{folder_gen_audio}/{file_name}_{index}"
    #                         time.sleep(10)
    #                         total_duration_sec = generate(
    #                             text= text,
    #                             file_name=file_audio)
    #                         data.append(
    #
    #                             {
    #                                 "text": text,
    #                                 "index": index,
    #                                 "file_audio": f'{file_audio}.wav',
    #                                 "timestamp": total_duration_sec,
    #
    #                             }
    #                         )
    #                 file_name_json = f'{folder_gen_audio}/data_output'
    #                 try:
    #                     with open(file_name_json, 'w', encoding='utf-8') as f:
    #                         # Sử dụng json.dump() để ghi đối tượng Python (data) vào file
    #                         # ensure_ascii=False: Đảm bảo ký tự tiếng Việt (Unicode) được lưu đúng
    #                         # indent=4: Giúp file JSON dễ đọc hơn bằng cách thụt lề 4 khoảng trắng
    #                         json.dump(data, f, ensure_ascii=False, indent=4)
    #
    #                     print(f"✅ Đã tạo và lưu dữ liệu vào file json: {file_name_json} thành công.")
    #
    #                 except Exception as e:
    #                     print(f"❌ Đã xảy ra lỗi khi ghi file json: {e}")
    #
    #             except Exception as e:
    #                 print(f"Lỗi đọc file {filename}: {e}")
    #             break

