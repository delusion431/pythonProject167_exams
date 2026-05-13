import os
from werkzeug.utils import secure_filename


class CloudStorageMock:
    def __init__(self, upload_folder):
        self.upload_folder = upload_folder
        if not os.path.exists(self.upload_folder):
            os.makedirs(self.upload_folder)


    def upload_file(self, file):
        if file and file.filename:
            filename = secure_filename(file.filename)
            save_path = os.path.join(self.upload_folder, filename)
            file.save(save_path)
            return f"/static/uploads/{filename}"
        return None