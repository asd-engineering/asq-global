<template>
  <div class="space-list-content" @click="openSpaceSettings">
    <WMButton
      data-gtm="vendor_dashboard_space_activation_button"
      small
      :green="!space.is_active"
      :class="['activation-btn accent', { activate: !space.is_active }]"
      :icon-class-name="`fa-solid fa-toggle-${
        !space.is_active ? 'on' : 'off'
      } fa-xs`"
      @click.stop="changeStatus"
    >
      <span style="margin-left: 5px">{{
        $tc('space.activation_button', +space.is_active)
      }}</span>
    </WMButton>
    <div class="space-list-item" :class="{ inactive: !space.is_active }">
      <div class="left">
        <div v-if="space.space_booking_type === 'DIRECT'" class="ellipse">
          <svg
            width="14"
            height="18"
            viewBox="0 0 14 18"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
          >
            <path
              d="M13.5749 6.95835C13.5056 6.82092 13.3997 6.70535 13.2688 6.62445C13.1379 6.54355 12.9871 6.50048 12.8332 6.50002H8.66655V1.50002C8.67549 1.31725 8.62403 1.13663 8.52011 0.986016C8.41619 0.835406 8.26559 0.723188 8.09155 0.666682C7.92424 0.611635 7.74379 0.611016 7.5761 0.664915C7.40842 0.718814 7.26212 0.824458 7.15822 0.966682L0.491551 10.1333C0.408023 10.2541 0.357867 10.3947 0.34616 10.541C0.334453 10.6874 0.361611 10.8342 0.424885 10.9667C0.483153 11.1181 0.584375 11.2493 0.716126 11.344C0.847877 11.4388 1.00442 11.493 1.16655 11.5H5.33322V16.5C5.33335 16.6757 5.38903 16.8469 5.4923 16.9891C5.59557 17.1313 5.74114 17.2372 5.90822 17.2917C5.99194 17.3176 6.07891 17.3317 6.16655 17.3333C6.29804 17.3337 6.42774 17.3029 6.54506 17.2435C6.66237 17.1841 6.76397 17.0978 6.84155 16.9917L13.5082 7.82502C13.598 7.70068 13.6517 7.55398 13.6635 7.40106C13.6753 7.24815 13.6446 7.09495 13.5749 6.95835ZM6.99988 13.9333V10.6667C6.99988 10.4457 6.91209 10.2337 6.75581 10.0774C6.59953 9.92115 6.38756 9.83335 6.16655 9.83335H2.83322L6.99988 4.06668V7.33335C6.99988 7.55436 7.08768 7.76632 7.24396 7.9226C7.40024 8.07888 7.6122 8.16668 7.83322 8.16668H11.1666L6.99988 13.9333Z"
              fill="black"
            />
          </svg>
        </div>
        <img
          :src="advertisedImage"
          width="120"
          height="84"
          alt="Space image"
          loading="lazy"
        />
      </div>
      <div class="right">
        <div class="name">
          {{ space.internal_name }} #{{ space.space_reference }}
        </div>
        <div class="description">
          {{ space.space_description | truncate(100, '...') }}
        </div>
        <div class="tags tags-desktop">
          <div v-for="(tag, index) in tags" :key="index" class="tag">
            {{ tag }}
          </div>
        </div>
      </div>
    </div>
    <div class="status">
      {{ $t('space.status.approved').toUpperCase() }}
    </div>
    <div class="tags tags-mobile">
      <div v-for="(tag, index) in tags" :key="index" class="tag">
        {{ tag }}
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { currencyFilter } from '@/util/templateFilters';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import { useOrganisationServiceFeeQuery } from '@/generated-types/graphql.types';
import { withAuthQueryHook } from '@/util/hooks';
import { computed, defineComponent, SetupContext } from '@vue/composition-api';

export default defineComponent({
  props: {
    space: {
      type: Object as () => any,
      default: () => {}
    },
    venueId: {
      type: Number,
      default: null
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const { result } = withAuthQueryHook(useOrganisationServiceFeeQuery)(
      {},
      {
        clientId: 'legacy'
      }
    );
    const vatRate = computed<string>(
      () => `${result?.value?.viewerApiKey?.getApiOrganisation?.vatRate}% `
    );
    const price = computed<number>(
      () => parseFloat(props.space?.half_day_price) || 0
    );
    const tags = computed<string[]>(() => {
      const priceTagParams = {
        price: currencyFilter(price.value),
        rate: vatRate.value
      };
      return [
        `${root.$tc('spaces.venue.price_tag_label', 0, priceTagParams)}`,
        `${props.space?.max_guests} ${root.$i18n.t('spaces.venue.max_guests')}`,
        `${props.space?.space_categories?.length} ${root.$i18n.t(
          'spaces.venue.activities'
        )}`
      ];
    });
    const advertisedImage = computed<string>(() => {
      const img =
        props.space?.space_images?.find(el => el.order === 0)?.image_url +
        '?tr=w-120'; // Use 120px width thumbnail
      return img || '/img/common/placeholder-image.png';
    });
    const openSpaceSettings = (): void => {
      globalThis.$router.push({
        name: ROUTE_LIST_NAMES.SPACE_SETTINGS.MAIN,
        params: { venueId: props.venueId, spaceId: props.space?.space_id }
      });
    };
    const changeStatus = (): void => {
      globalThis.$router.push({
        name: ROUTE_LIST_NAMES.SPACE_SETTINGS.MAIN,
        params: {
          venueId: props.venueId,
          spaceId: props.space?.space_id
        },
        query: {
          status: true
        }
      });
    };

    return {
      advertisedImage,
      price,
      tags,
      vatRate,
      changeStatus,
      openSpaceSettings
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.space-list-content {
  padding: 0 8px 0 8px;
  position: relative;
  @include mixins.list-item-hover;

  .activation-btn {
    position: absolute;
    top: 40px;
    right: 10px;
    z-index: 1;

    @media #{var.$small} {
      top: 25px;
    }
  }

  .activate {
    animation: pulse 2s infinite;
  }

  @-webkit-keyframes pulse {
    0% {
      -webkit-box-shadow: 0 0 0 0 var.$blue-1;
    }
    70% {
      -webkit-box-shadow: 0 0 0 10px var.$blue-1;
    }
    100% {
      -webkit-box-shadow: 0 0 0 0 var.$blue-1;
    }
  }
  @keyframes pulse {
    0% {
      -moz-box-shadow: 0 0 0 0 var.$blue-1;
      box-shadow: 0 0 0 0 var.$blue-1;
    }
    70% {
      -moz-box-shadow: 0 0 0 10px rgba(204, 169, 44, 0);
      box-shadow: 0 0 0 10px rgba(204, 169, 44, 0);
    }
    100% {
      -moz-box-shadow: 0 0 0 0 rgba(204, 169, 44, 0);
      box-shadow: 0 0 0 0 rgba(204, 169, 44, 0);
    }
  }

  .status {
    display: inline-block;
    right: 0;
    top: 76px;
    background: var.$blue-4;
    border-radius: 4px;
    padding: 4px 9px;
    font-weight: bold;
    margin-bottom: 15px;
    @media #{var.$medium, var.$small} {
      right: 105px;
      top: 25px;
      margin-bottom: 10px;
    }
  }
}

.space-list-item {
  display: flex;
  padding: 28px 0 10px 0;
  border-top: var.$border-1-gray;
  position: relative;

  &.inactive {
    opacity: 0.5;
  }

  .left {
    width: 120px;
    margin-right: 18px;
    position: relative;

    .ellipse {
      position: absolute;
      width: 28px;
      height: 28px;
      background: var.$blue-4;
      border-radius: 100%;
      display: flex;
      align-items: center;
      justify-content: center;
      bottom: 8px;
      right: 5px;
    }

    img {
      height: auto;
    }
  }

  .right {
    @media #{var.$small} {
      margin-top: 40px;
    }
  }
  .name {
    font-weight: 500;
    font-size: 18px;
    line-height: 24px;
  }

  .description {
    font-size: 14px;
    color: var.$dark-3;
  }
}
.tags {
  display: flex;
  margin-top: 13px;

  &-desktop {
    @media #{var.$small} {
      display: none;
    }
  }

  &-mobile {
    display: none;
    @media #{var.$small} {
      display: flex;
      margin-bottom: 15px;
    }
  }

  .tag {
    padding: 4px 9px;
    background: var.$white;
    border: var.$border-1-gray;
    box-sizing: border-box;
    border-radius: 4px;
    margin-right: 8px;
    font-weight: 500;
    font-size: 14px;
    &:first-child {
      @media #{var.$small} {
        min-width: 45%;
      }
    }
  }
}
.edit-space {
  margin-bottom: 15px;
  margin-left: 140px;

  @media #{var.$small} {
    margin-left: 0;
  }
}
</style>
