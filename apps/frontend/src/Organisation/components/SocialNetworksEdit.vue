<template>
  <div class="wrapper">
    <div class="wrapper__label">
      <span class="wrapper__label-title">{{
        $t('organisation.editing_page.social_links')
      }}</span>
      <Popover :offset="[100, 10]">
        <div><i class="fa-solid fa-circle-question fa-sm" /></div>
        <div slot="content" class="social-media-question">
          {{ $t('organisation.editing_page.social_links_popup') }}
        </div>
      </Popover>
    </div>
    <div class="social-networks-edit">
      <div
        v-for="item in items"
        :key="item.social_media_id"
        class="social-networks-edit__item"
        @click="editItem(item)"
      >
        <img
          :src="`https://media.asq.global/gallery/assets/common/${item.social_media_name}.png?tr=w-50,h-50`"
          :alt="item.social_media_name"
          :class="[
            'social-networks-edit__icon',
            { active: socialLabel === item.social_media_name },
            { filled: isSocialMediaExists(item.social_media_id) }
          ]"
          loading="lazy"
        />
        <div
          :class="[
            'arrow-down',
            { active: socialLabel === item.social_media_name },
            { focused }
          ]"
        >
          <div class="inner-arrow" />
        </div>
      </div>
    </div>
    <div :class="['social-media-input', { active: showInput }]">
      <WMInput
        ref="socialInput"
        data-gtm="collection_page_social_network_name_input"
        :value="socialLink"
        :placeholder="mockedPlaceholders[socialLabel]"
        @focus="focused = true"
        @blur="onBlur"
        @input="updateItemValue"
      />
    </div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  computed,
  SetupContext
} from '@vue/composition-api';
import Popover from '@/components/Popover.vue';
import {
  useGetSocialMediaQuery,
  GetSocialMediaQuery,
  GetSocialMediaQueryVariables,
  SocialMedia
} from '@/generated-types/graphql.types';
import { mockedPlaceholders } from '@/Organisation/organisation.const';
import { ISocialMedia } from '@/Organisation/organisation.types';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import { Nullable, Undefined } from '@/typings/global';

export default defineComponent({
  components: {
    Popover
  },
  props: {
    socialMedia: {
      type: Array as () => Array<ISocialMedia>,
      default: () => []
    },
    website: {
      type: String,
      default: ''
    }
  },
  setup(props, context: SetupContext) {
    const { root, emit } = context;
    const {
      result
    }: UseQueryReturn<GetSocialMediaQuery, GetSocialMediaQueryVariables> =
      useGetSocialMediaQuery();

    const allSocialMedia = computed<SocialMedia[]>(
      () => result.value?.get_all_social_media || []
    );
    const items = computed<SocialMedia[]>(() => [
      { social_media_id: 100, social_media_name: 'website2', label_id: 1 },
      ...allSocialMedia.value
    ]);

    const socialLink = ref<Undefined<string>>('');
    const socialLabel = ref<string>('');
    const socialId = ref<Nullable<number>>(null);
    const socialInput = ref<Undefined<Nullable<HTMLInputElement>>>(undefined);
    const showInput = ref<boolean>(false);
    const focused = ref<boolean>(false);

    const editItem = (item: SocialMedia): void => {
      const smi = props.socialMedia.find(
        el => el.social_media_id === item.social_media_id
      );
      if (socialLabel.value && socialLabel.value === item.social_media_name) {
        socialLabel.value = '';
        socialId.value = null;
        showInput.value = false;
      } else {
        showInput.value = true;
        socialLabel.value = item.social_media_name;
        socialLink.value =
          item.social_media_id === 100 ? props.website : smi?.social_media_link;
        socialId.value = item.social_media_id;
        root.$nextTick(() => {
          if (socialInput.value) {
            socialInput.value.$el.getElementsByTagName('input')[0].focus();
          }
        });
      }
    };

    const onBlur = (): void => {
      focused.value = false;
      showInput.value = false;
      socialLabel.value = '';
    };

    const updateItemValue = (value: string): void => {
      emit('update', { network: socialId.value, value });
    };

    const isSocialMediaExists = (socialMediaId: number): boolean => {
      if (socialMediaId === 100) {
        return !!props.website;
      } else {
        return !!props.socialMedia.find(
          el => el.social_media_id === socialMediaId
        );
      }
    };

    return {
      allSocialMedia,
      focused,
      items,
      mockedPlaceholders,
      showInput,
      socialInput,
      socialLabel,
      socialLink,
      editItem,
      isSocialMediaExists,
      onBlur,
      updateItemValue
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.wrapper {
  transition: all 0.5s ease;
  margin: 30px 0;

  &__label {
    display: flex;
    color: var.$dark-3;
    margin-bottom: 12px;
    position: relative;
    @include mixins.font-14px-20lh-Regular;
    &-title {
      margin-right: 10px;
    }
  }
}
.social-networks-edit {
  display: flex;
  cursor: pointer;
  &__item {
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: center;
    height: 75px;
  }
  &__icon {
    border-radius: 50%;
    width: 50px;
    transition: 0.4s ease-in-out;
    -webkit-filter: grayscale(100%);
    -moz-filter: grayscale(100%);
    -o-filter: grayscale(100%);
    -ms-filter: grayscale(100%);
    filter: grayscale(100%);
    opacity: 0.6;
    margin: auto auto 2px;

    &.active {
      box-shadow: var.$shadow-dark-2;
      border-radius: 5px;
    }
    &.filled {
      box-shadow: var.$shadow-dark-2;
      filter: grayscale(0%);
      opacity: 1;
    }
  }
}
.social-media-input {
  display: none;

  &.active {
    display: flex;
  }
}
.arrow-down {
  width: 0;
  height: 0;
  margin: auto;
  margin-bottom: -2px;
  border-left: 22px solid transparent;
  border-right: 22px solid transparent;
  border-bottom: 22px solid var.$white;

  &.active {
    z-index: 1;
    border-bottom-color: var.$gray-border;

    &.focused {
      border-bottom-color: var.$dark-1;
    }
  }

  .inner-arrow {
    position: relative;
    right: 20px;
    bottom: -2px;
    width: 0;
    height: 0;
    border-left: 20px solid transparent;
    border-right: 20px solid transparent;
    border-bottom: 20px solid var.$white;
  }
}
.social-media-question {
  z-index: 9999;
  width: 200px;
  background-color: var.$white;
  box-shadow: var.$shadow-dark-2;
  border-radius: 4px;
  padding: 14px;
  color: var.$dark-1;
}
</style>
