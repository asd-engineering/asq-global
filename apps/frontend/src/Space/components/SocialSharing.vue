<template>
  <ModalPopup @close="$emit('close')">
    <h1>{{ $t('common.social_sharing.title') }}</h1>
    <h3>{{ $t('common.social_sharing.subtitle') }}</h3>
    <div v-if="data" class="modal-result-popup">
      <div v-for="(item, key) in options" :key="key">
        <ShareNetwork
          v-if="item.social"
          :network="item.name"
          :url="sharedData.link"
          :title="sharedData.name"
          :description="sharedData.description"
          :quote="sharedData.description"
          hashtags="asqglobal"
        >
          <WMButton
            :class="['track', 'socialshare', item.name]"
            :icon-class-name="item.iconName"
            straight
            color="accent"
            @click="onSocialShareButtonClick(item.name)"
          >
            <span style="margin-left: 5px">{{
              $t(`common.social_sharing.${item.name}`)
            }}</span>
          </WMButton>
        </ShareNetwork>
        <div v-else>
          <WMButton
            :icon-class-name="item.iconName"
            straight
            color="accent"
            @click="copyLink"
          >
            <span style="margin-left: 5px">{{
              $t(`common.social_sharing.${item.name}`)
            }}</span>
          </WMButton>
        </div>
      </div>
    </div>
  </ModalPopup>
</template>

<script lang="ts">
import { defineComponent, computed, SetupContext } from '@vue/composition-api';
import ModalPopup from '@/shared/components/ModalPopup.vue';
import { SpaceRoutes } from '@/Space/space.const';
import { VenueRoutes } from '@/Venue/venue.const';
import { useToast } from 'vue-toastification/composition';

export default defineComponent({
  components: {
    ModalPopup
  },
  props: {
    data: {
      type: Object,
      default: () => {}
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const toast = useToast();
    const options = [
      {
        name: 'facebook',
        social: true,
        iconName: 'fa-brands fa-facebook fa-lg pre-icon'
      },
      {
        name: 'twitter',
        social: true,
        iconName: 'fa-brands fa-x-twitter fa-lg pre-icon'
      },
      {
        name: 'linkedin',
        social: true,
        iconName: 'fa-brands fa-linkedin fa-lg pre-icon'
      },
      {
        name: 'copy',
        social: false,
        iconName: 'fa-solid fa-copy fa-lg pre-icon'
      },
      {
        name: 'email',
        social: true,
        iconName: 'fa-solid fa-envelope fa-lg pre-icon'
      }
    ];
    const sharedData = computed(() => {
      if (!props.data) return {};
      let model;
      let modelName;
      let modelDescription;
      if (props.data.venue_id || props.data.venueId) {
        model = 'venue';
        modelName = props.data.venue_name || props.data.venueName;
        modelDescription =
          props.data.venue_description || props.data.description;
      } else {
        model = 'space';
        modelName = props.data.internal_name
          ? `${props.data.venue.venue_name} - ${props.data.internal_name}`
          : props.data.space_name || props.data.name;
        modelDescription = `${root.$i18n.t('filter.label_price_from', {
          price: props.data.half_day_price
        })} ${
          props.data.space_booking_type === 'DIRECT'
            ? root.$i18n.t('filter.label_direct')
            : ''
        }`;
      }

      const route = model === 'venue' ? VenueRoutes.VENUE : SpaceRoutes.SPACE;
      const spaceUrl = props.data.space_url || props.data.spaceUrl;
      const venueUrl = props.data.venue_url || props.data.venueUrl;
      const url = model === 'venue' ? venueUrl : spaceUrl;
      return {
        name: modelName,
        description: modelDescription,
        link: `${window.location.origin}/${route}${url}`
      };
    });
    const copyLink = () => {
      (root as any).$copyText(sharedData.value.link);
      toast.success(root.$i18n.t('common.social_sharing.link_copied'));
    };

    const onSocialShareButtonClick = (socialNetworkName: string): void => {
      if (!socialNetworkName || !props.data) return;

      // Track event
      globalThis.$gtm.trackEvent({
        event: `${props.data.venue_id ? 'venue' : 'space'}_social_share`,
        category: 'social',
        action:
          `${props.data.venue_id ? 'venue' : 'space'}_shared_` +
          socialNetworkName,
        label: `${props.data.venue_id ? 'venue' : 'space'}_social_share`,
        value: socialNetworkName,
        noninteraction: false
      });
    };

    return {
      options,
      sharedData,
      copyLink,
      onSocialShareButtonClick
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.modal-popup ::v-deep {
  .modal {
    padding: 28px !important;
  }
}

.modal-result-popup {
  padding: 10px 0 21px;
  a,
  button {
    margin-top: 12px;
  }
}

h1 {
  width: 100%;
  @include mixins.font-28px-38lh-Black;
}
h3 {
  width: 100%;
  @include mixins.font-16px-22lh-Regular;
}
</style>
