import os
import json

folder = "data/conversation_output"

all_ai_texts = []
# count = 0
for filename in os.listdir(folder):

    if filename.endswith(".json"):
        file_name = filename[:-5]
        folder_gen_audio = f"data/audio/{file_name}"
        os.makedirs(folder_gen_audio, exist_ok=True)
        filepath = os.path.join(folder, filename)
        # count+=1
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            # print(count)
            # continue
            # Lấy conversation_log nếu có
            conv_log = data.get("conversation_log", [])

            data = []
            for index, turn in enumerate(conv_log):
                if turn.get("from") == "ai":
                    text = turn.get("value", "")
                    print(f"---------------{index}-----------")
                    print(text)
                    file_audio = f"{folder_gen_audio}/{file_name}_{index}.wav"
                    data.append(
                        {
                            "text": text,
                            "index": index,
                            "file_audio": file_audio,

                        }
                    )
            file_name_json = f'{folder_gen_audio}/data_output'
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

    break