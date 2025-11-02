import { uploadImage } from '@/shared/api-modules/application.api';
import {
  IMAGE_VALIDATION_ERRORS,
  IMAGE_VALIDATION_RULES,
  AVAILABLE_IMAGE_MEDIA_TYPES
} from '@/shared/const';
import { reactive } from '@vue/composition-api';
import { Nullable } from '@/typings/global';

class ImageModel {
  _state = reactive<{
    id: Nullable<string>;
    uuid: Nullable<string>;
    dataURI: Nullable<string>;
    fileContainer: Nullable<File>;
    url: Nullable<string>;
    advertised: Nullable<boolean>;
    error: Nullable<string>;
    uploading: boolean;
    entityType: Nullable<string>;
  }>({
    id: null,
    uuid: null,
    dataURI: null,
    fileContainer: null,
    url: null,
    advertised: null,
    error: null,
    uploading: false,
    entityType: null
  });

  constructor(props: any): void {
    this._state.entityType = props ? props.type : null;
    this._state.advertised = false;
  }

  get error(): string {
    return this._state.error;
  }

  set error(value: string): void {
    this._state.error = value;
  }

  get file(): any {
    return this._state.fileContainer;
  }

  set file(value: File) {
    if (!AVAILABLE_IMAGE_MEDIA_TYPES.includes(value.type)) {
      this.error = IMAGE_VALIDATION_ERRORS.UNAVAILABLE_FORMAT;
    }

    if (value.size > IMAGE_VALIDATION_RULES.MAX_SIZE) {
      this.error = IMAGE_VALIDATION_ERRORS.TOO_BIG;
    }

    this._state.fileContainer = value;
    const reader: FileReader = new FileReader();
    reader.readAsDataURL(value);
    reader.onload = (): void => {
      this._state.dataURI = reader.result;
      const image: HTMLImageElement = new Image();
      image.src = reader.result;
      image.onload = (): void => {
        if (image.width < IMAGE_VALIDATION_RULES.MIN_WIDTH) {
          this.error = IMAGE_VALIDATION_ERRORS.WRONG_SIZE;
        }
        if (image.height < IMAGE_VALIDATION_RULES.MIN_HEIGHT) {
          this.error = IMAGE_VALIDATION_ERRORS.WRONG_SIZE;
        }
        if (!this.error) {
          const fileModel: FormData = new FormData();
          fileModel.append('image', value);
          fileModel.append('entity_type', this._state.entityType);
          this._state.uploading = true;
          uploadImage(fileModel).then(
            response => {
              this._state.id = response.image_id;
              this._state.uploading = false;
            },
            error => {
              this._state.uploading = false;
              console.log('Uploading error', error);
            }
          );
        }
      };
    };
    reader.onerror = function err(error: any): void {
      console.log('Image loading error: ', error);
    };
  }

  get url(): string {
    return this._state.url;
  }

  set url(value: string): void {
    this._state.url = value;
  }

  get src(): string {
    return this._state.dataURI || this.url;
  }

  get advertised(): boolean {
    return this._state.advertised;
  }

  set advertised(value: boolean): void {
    this._state.advertised = value;
  }

  get id(): string {
    return this._state.id;
  }

  set id(value: string): void {
    this._state.id = value;
  }

  get uuid(): string {
    return this._state.uuid;
  }

  set uuid(value: string): void {
    this._state.uuid = value;
  }

  get uploading(): boolean {
    return this._state.uploading;
  }

  set uploading(value: boolean): void {
    this._state.uploading = value;
  }
}

export default ImageModel;
