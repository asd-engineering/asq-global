<template>
  <div :class="!isOnBottom ? 'social-share' : 'social-share-bottom'">
    <div v-for="(item, key) in options" :key="key">
      <ShareNetwork
        :network="item.name"
        :url="sharedData.link | utm(item.name, sharedData.name)"
        :title="sharedData.name | newlines"
        :description="sharedData.description"
        :quote="sharedData.description"
        hashtags="#asq #vergaderen #ontmoeten #goedontmoeten"
      >
        <WMButton
          :class="['track', 'socialshare', item.name]"
          :icon="item.iconName"
          color="accent"
          :title="$t('social.share_' + item.iconName)"
          @click="onSocialShareButtonClick(item.name)"
        />
      </ShareNetwork>
    </div>
  </div>
</template>
<script lang="ts">
import { defineComponent, computed } from '@vue/composition-api';

export default defineComponent({
  filters: {
    utm: function (value, network, blog) {
      return `${value}?utm_source=visitor&utm_medium=${network}&utm_campaign=blogshare&utm_id=blog_${encodeURIComponent(
        blog.replaceAll(' ', '_').toLowerCase()
      )}}`;
    },
    newlines: function (value) {
      return value + '\n\n';
    }
  },
  props: {
    data: {
      type: Object as () => any,
      default: () => {}
    },
    isOnBottom: {
      type: Boolean,
      default: false
    }
  },
  setup(props) {
    const options = [
      { name: 'linkedin', iconName: 'linkedin', social: true },
      { name: 'twitter', iconName: 'x', social: true },
      { name: 'facebook', iconName: 'facebook', social: true },
      { name: 'pinterest', iconName: 'pinterest', social: true }
    ];
    const sharedData = computed<{
      name: string;
      description: string;
      link: string;
    }>(() => {
      return {
        name: props.data.title,
        description: props.data.description,
        link: props.data.link
      };
    });

    const onSocialShareButtonClick = socialNetworkName => {
      if (!socialNetworkName || !sharedData.value) return;

      // Send event
      globalThis.$gtm.trackEvent({
        event: 'blog_share',
        category: 'social',
        action: 'blog_share_social',
        label: 'User has shared a blog article',
        value: socialNetworkName,
        noninteraction: false
      });
    };

    return {
      options,
      sharedData,
      onSocialShareButtonClick
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.social-share {
  display: flex;
  float: right;
  margin-top: -30px;
  padding-right: 10px;

  &-bottom {
    display: flex;

    div {
      padding: 5px;
    }
  }

  @media #{var.$small} {
    margin-top: 0;
    margin-bottom: 20px;
  }

  div {
    padding: 5px;
  }
}
::v-deep {
  button {
    padding: 5px 10px !important;
    img {
      width: 25px;
      height: 25px;
      position: relative !important;
      left: 0 !important;
    }
  }
}
</style>
