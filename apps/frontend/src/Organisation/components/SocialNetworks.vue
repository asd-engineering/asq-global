<template>
  <div class="social-networks">
    <div v-if="website" class="social-networks__item">
      <a :href="getClickableLink(website)" target="_blank">
        <img
          src="https://media.asq.global/gallery/assets/common/website2.png?tr=w-50,h-50"
          alt="website-icon"
          class="social-networks__icon website-icon"
          loading="lazy"
        />
      </a>
    </div>
    <div v-for="(item, key) in items" :key="key" class="social-networks__item">
      <a :href="getClickableLink(item.social_media_link)" target="_blank">
        <img
          :src="`https://media.asq.global/gallery/assets/common/${item.social_media_name}.png?tr=w-50,h-50`"
          :alt="item.social_media_name"
          class="social-networks__icon"
          loading="lazy"
        />
      </a>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { CollectionSocialMedia } from '@/generated-types/graphql.types';

export default defineComponent({
  props: {
    items: {
      type: Array as () => Array<CollectionSocialMedia>,
      default: () => []
    },
    website: {
      type: String,
      default: ''
    }
  },
  setup() {
    const getClickableLink = (link: string): string =>
      link.startsWith('http://') || link.startsWith('https://')
        ? link
        : `http://${link}`;

    return {
      getClickableLink
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.social-networks {
  margin-top: 30px;
  padding: 15px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  cursor: pointer;

  @media #{var.$small} {
    margin-bottom: 30px;
  }

  &__item {
    display: flex;
    justify-content: space-between;
    flex-direction: row;

    &:hover {
      .social-networks__icon {
        box-shadow: var.$shadow-dark-2;
        border-radius: 5px;
        filter: grayscale(0%);
        opacity: 1;
      }
      .website-icon {
        border-radius: 50%;
      }
    }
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
  }
}
</style>
