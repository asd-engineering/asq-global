<template>
  <ModalPopup @close="$emit('close')">
    <h1>
      {{
        couponData
          ? $t('coupon.edit_coupon_modal.modal_title')
          : $t('coupon.create_coupon_modal.modal_title')
      }}
    </h1>
    <form class="create-coupon-form" @submit.prevent="handleSubmit($v.form)">
      <div id="wrapper" class="create-coupon-form-wrapper">
        <div class="create-coupon-form-input">
          <InputHeader
            :title="$t('coupon.create_coupon_modal.coupon_code_input.title')"
            :popover-content="
              $t('coupon.create_coupon_modal.coupon_code_input.helper_text')
            "
            required
          />
          <WMInput
            v-model="$v.form.couponCode.$model"
            :placeholder="
              $t('coupon.create_coupon_modal.coupon_code_input.placeholder')
            "
            :max-length="50"
          />
        </div>
        <div class="create-coupon-form-input">
          <InputHeader
            :title="
              $t('coupon.create_coupon_modal.coupon_code_description.title')
            "
            :popover-content="
              $t(
                'coupon.create_coupon_modal.coupon_code_description.helper_text'
              )
            "
          />
          <WMTextArea
            v-model="$v.form.couponCodeDescription.$model"
            :placeholder="
              $t(
                'coupon.create_coupon_modal.coupon_code_description.placeholder'
              )
            "
          />
        </div>
        <div class="create-coupon-form-date-time-selectors">
          <div class="create-coupon-form-input">
            <InputHeader
              :title="
                $t('coupon.create_coupon_modal.valid_from_selector.title')
              "
              :popover-content="
                $t('coupon.create_coupon_modal.valid_from_selector.helper_text')
              "
              required
            />
            <DatePicker
              v-model="$v.form.startsFrom.$model"
              type="datetime"
              format="YYYY-MM-DD HH:mm"
              value-type="YYYY-MM-DD HH:mm"
              :minute-step="5"
              :lang="lang"
              :show-time-panel="showTimePanel"
              :editable="false"
              :disabled-date="disabledDates"
              @close="handleOpenChange"
            >
              <template #footer>
                <button class="mx-btn mx-btn-text" @click="toggleTimePanel">
                  {{
                    showTimePanel
                      ? $t('coupon.select_date')
                      : $t('coupon.select_time')
                  }}
                </button>
              </template>
            </DatePicker>
          </div>
          <div class="create-coupon-form-input">
            <InputHeader
              :title="$t('coupon.create_coupon_modal.valid_to_selector.title')"
              :popover-content="
                $t('coupon.create_coupon_modal.valid_to_selector.helper_text')
              "
            />
            <DatePicker
              v-model="$v.form.expiresAt.$model"
              type="datetime"
              format="YYYY-MM-DD HH:mm"
              value-type="YYYY-MM-DD HH:mm"
              :minute-step="5"
              :lang="lang"
              :show-time-panel="showTimePanel"
              :editable="false"
              :disabled-date="disabledDates"
              @close="handleOpenChange"
            >
              <template #footer>
                <button class="mx-btn mx-btn-text" @click="toggleTimePanel">
                  {{
                    showTimePanel
                      ? $t('coupon.select_date')
                      : $t('coupon.select_time')
                  }}
                </button>
              </template>
            </DatePicker>
          </div>
        </div>
        <div class="create-coupon-form-input">
          <InputHeader
            :title="$t('coupon.create_coupon_modal.discount_rate_input.title')"
            :popover-content="
              $t('coupon.create_coupon_modal.discount_rate_input.helper_text')
            "
            required
          />
          <WMInput
            v-model="$v.form.discountRate.$model"
            :input-type="'number'"
            :max="100"
            placeholder="25%"
            :append="$v.form.discountRate.$model ? '%' : ''"
          />
        </div>
        <div class="create-coupon-form-input">
          <InputHeader
            :title="$t('coupon.create_coupon_modal.usage_limit_input.title')"
            :popover-content="
              $t('coupon.create_coupon_modal.usage_limit_input.helper_text')
            "
          />
          <WMInput
            v-model="$v.form.usageLimit.$model"
            :input-type="'number'"
            :max="999"
            placeholder="1"
          />
        </div>
        <div class="create-coupon-form-input checkbox">
          <WMCheckbox
            v-model="$v.form.isMultiUse.$model"
            :label="
              $t('coupon.create_coupon_modal.reusable_coupon_checkbox.title')
            "
          />
          <Popover :offset="[-120, 0]">
            <div class="popover-icon">
              <i class="fa-solid fa-circle-question fa-sm" />
            </div>
            <div slot="content" class="popover-content">
              {{
                $t(
                  'coupon.create_coupon_modal.reusable_coupon_checkbox.helper_text'
                )
              }}
            </div>
          </Popover>
        </div>
        <div class="create-coupon-form-input checkbox">
          <WMCheckbox
            v-model="$v.form.isActive.$model"
            :label="
              $t(
                'coupon.create_coupon_modal.activate_immediately_checkbox.title'
              )
            "
          />
          <Popover :offset="[-120, 0]">
            <div class="popover-icon">
              <i class="fa-solid fa-circle-question fa-sm" />
            </div>
            <div slot="content" class="popover-content">
              {{
                $t(
                  'coupon.create_coupon_modal.activate_immediately_checkbox.helper_text'
                )
              }}
            </div>
          </Popover>
        </div>
        <div class="create-coupon-form-input">
          <InputHeader
            :title="
              $t('coupon.create_coupon_modal.select_the_space_dropdown.title')
            "
            required
            :popover-content="
              $t(
                'coupon.create_coupon_modal.select_the_space_dropdown.helper_text'
              )
            "
          />
          <WMSelect
            v-model="$v.form.spaceId.$model"
            inline
            :dropdown-data="spaces"
            @onSelect="handleScroll"
          />
        </div>
      </div>
      <div class="create-coupon-form-buttons">
        <WMButton
          type="submit"
          :disabled="$v.form.$invalid || isEqual(form, couponBackup)"
          :icon-class-name="
            couponData
              ? 'fa-solid fa-pen fa-sm'
              : 'fa-solid fa-plus-circle fa-sm'
          "
        >
          <span style="margin-left: 5px">{{
            couponData
              ? $t('coupon.edit_coupon_modal.button_edit')
              : $t('coupon.create_coupon_modal.button_add')
          }}</span>
        </WMButton>
        <WMButton
          danger
          icon-class-name="fa-solid fa-ban fa-sm"
          @click="$emit('close')"
        >
          <span style="margin-left: 5px">{{
            $t('coupon.create_coupon_modal.button_cancel')
          }}</span>
        </WMButton>
      </div>
    </form>
  </ModalPopup>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  ref,
  watch,
  SetupContext
} from '@vue/composition-api';
import ModalPopup from '@/shared/components/ModalPopup.vue';
import { Validation, validationMixin } from 'vuelidate';
import { serverValidationMixin } from '@/util/validation';
import {
  maxLength,
  maxValue,
  minValue,
  numeric,
  required
} from 'vuelidate/lib/validators';
import Popover from '@/components/Popover.vue';
import {
  useGetVenueAndSpacesByVenueIdQuery,
  useAddCouponMutation,
  useEditCouponMutation
} from '@/generated-types/graphql.types';
import DatePicker from 'vue2-datepicker';
import 'vue2-datepicker/index.css';
import InputHeader from '@/components/InputHeader.vue';
import { cloneDeep, isEqual } from 'lodash';
import { useToast } from 'vue-toastification/composition';

export default defineComponent({
  name: 'CreateCouponModal',
  components: {
    InputHeader,
    DatePicker,
    ModalPopup,
    Popover
  },
  mixins: [validationMixin, serverValidationMixin],
  validations: {
    form: {
      couponCode: {
        required,
        maxLength: maxLength(50)
      },
      couponCodeDescription: {
        maxLength: maxLength(500)
      },
      discountRate: {
        required,
        numeric,
        maxValue: maxValue(100),
        minValue: minValue(1)
      },
      expiresAt: {},
      isActive: {},
      isMultiUse: {},
      spaceId: {},
      startsFrom: {
        required
      },
      usageLimit: {
        numeric,
        maxValue: maxValue(999),
        minValue: minValue(1)
      }
    }
  },
  props: {
    venueId: {
      type: Number,
      default: null
    },
    couponData: {
      type: Object,
      default: null
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const form = ref({
      venueId: props.venueId,
      couponCode: '',
      couponCodeDescription: '',
      couponId: null,
      discountRate: null,
      isActive: true,
      isMultiUse: false,
      usageLimit: null,
      spaceId: null,
      startsFrom: null,
      expiresAt: null
    });
    const toast = useToast();

    const couponBackup = ref<object>(null);

    const lang = {
      formatLocale: {
        firstDayOfWeek: 1
      }
    };
    const disabledDates = date => {
      const yesterday = new Date();
      yesterday.setDate(yesterday.getDate() - 1);
      return date <= yesterday;
    };

    const { result } = useGetVenueAndSpacesByVenueIdQuery({
      venueId: props.venueId
    });
    const { mutate: createCoupon } = useAddCouponMutation({});
    const { mutate: editCoupon } = useEditCouponMutation({});

    const spaces = computed(() => {
      const res = [
        {
          label: root.$i18n.t(
            'coupon.create_coupon_modal.for_all_spaces_label'
          ),
          value: null,
          key: null
        }
      ];
      result.value?.specific_venue.venue_spaces.forEach(space => {
        res.push({
          label: space.internal_name,
          value: space.space_id,
          key: space.space_id
        });
      });
      return res;
    });

    watch(
      () => props.couponData,
      data => {
        if (data) {
          form.value.couponCode = data.couponCode;
          form.value.couponCodeDescription = data.description;
          form.value.couponId = data.couponId;
          form.value.discountRate = data.discount;
          form.value.isActive = data.isActive;
          form.value.isMultiUse = data.isMultiUse;
          form.value.usageLimit = data.usageLimit;
          form.value.spaceId = data.spaceId;
          form.value.venueId = data.spaceId ? null : props.venueId;
          form.value.startsFrom = data.startsFrom;
          form.value.expiresAt = data.expiresAt;

          couponBackup.value = cloneDeep(form.value);
        }
      },
      { immediate: true }
    );

    const showTimePanel = ref<boolean>(false);

    const handleOpenChange = () => {
      showTimePanel.value = false;
    };

    const toggleTimePanel = () => {
      showTimePanel.value = !showTimePanel.value;
    };

    watch(
      () => form.value.spaceId,
      val => {
        if (val) {
          form.value.venueId = null;
        } else {
          form.value.venueId = props.venueId;
        }
      },
      { immediate: true }
    );

    const handleSubmit = (createCouponForm: Validation) => {
      if (createCouponForm.$invalid) return;

      const {
        venueId,
        couponId,
        couponCode,
        couponCodeDescription,
        discountRate,
        isActive,
        isMultiUse,
        usageLimit,
        spaceId,
        startsFrom,
        expiresAt
      } = form.value;

      (!props.couponData
        ? createCoupon({
            coupon: {
              venue_id: venueId,
              space_id: spaceId,
              coupon_code: couponCode,
              coupon_description: couponCodeDescription,
              starts_from: startsFrom,
              expires_at: expiresAt,
              discount_percentage: discountRate,
              usage_limit: usageLimit,
              is_active: isActive,
              is_multi_use: isMultiUse
            }
          })
        : editCoupon({
            coupon: {
              venue_id: venueId,
              space_id: spaceId,
              coupon_code: couponCode,
              coupon_description: couponCodeDescription,
              coupon_id: couponId,
              starts_from: startsFrom,
              expires_at: expiresAt,
              discount_percentage: discountRate,
              usage_limit: usageLimit,
              is_active: isActive,
              is_multi_use: isMultiUse
            }
          })
      )
        .then(() => {
          emit('onSubmit');
          const text = props.couponData ? 'coupon_edited' : 'coupon_created';
          toast.success(root.$i18n.t(`coupon.toast_messages.${text}`));
        })
        .catch(() => {
          toast.error(root.$i18n.t('common.errors.coupon.code_exists'));
        });
    };

    const handleScroll = () => {
      const element = document.getElementById('wrapper');
      setTimeout(() => (element.scrollTop = element.scrollHeight), 300);
    };

    return {
      couponBackup,
      form,
      lang,
      showTimePanel,
      spaces,
      disabledDates,
      handleSubmit,
      handleOpenChange,
      handleScroll,
      isEqual,
      toggleTimePanel
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.modal-popup ::v-deep {
  .modal {
    width: 70%;
    height: 80%;
    max-width: 840px;
    max-height: 80%;
    @media #{var.$small} {
      width: 90%;
    }
    h1 {
      margin-bottom: 28px;
    }
  }
  .create-coupon-form {
    width: 100%;
    height: 100%;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    &-wrapper {
      height: 100%;
      padding: 0 62px;
      overflow-y: scroll;
      scroll-behavior: smooth;
      @media #{var.$small} {
        padding: 0 32px;
      }
      @media #{var.$small-s} {
        padding: 0 12px;
      }
    }
    &-input {
      position: relative;
      margin-bottom: 20px;
    }
    &-input.checkbox {
      .popover-icon {
        position: absolute;
        color: var.$blue-1;
        right: 0;
        top: 11px;
        cursor: pointer;
      }
    }
    .checkbox {
      padding: 4px 0;
    }
    &-date-time-selectors {
      display: flex;
      justify-content: space-between;
      @media (max-width: 660px) {
        flex-direction: column;
      }
      .create-coupon-form-input {
        width: 100%;
        margin-bottom: 12px;
        &:first-child {
          margin-right: 32px;
        }
      }
    }
    &-buttons {
      padding: 0 62px;
      display: flex;
      justify-content: space-between;
      margin-top: 20px;
      @media #{var.$small} {
        padding: 0 32px;
      }
      @media #{var.$small-s} {
        padding: 0 12px;
      }
      .ui-button {
        flex: 1 1 0;
        width: 0;
        height: 44px;
        &:first-child {
          margin-right: 36px;
          @media #{var.$small-s} {
            margin-right: 20px;
          }
        }
      }
    }
  }
}
</style>
