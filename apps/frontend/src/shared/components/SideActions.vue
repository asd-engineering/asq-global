<template>
  <div class="actions">
    <UnderConstruction
      v-if="constructionsPopupVisible"
      v-scroll-lock="constructionsPopupVisible"
      @close="constructionsPopupVisible = false"
    />
    <div class="listing">
      <div class="listing__wrapper">
        <div class="label">
          {{ $t(`${page}.side_actions.listing`) }}
        </div>
        <div class="listing-status">
          <div>{{ $t('space.status.approved') }}</div>
          <i class="fa-solid fa-check fa-xs icon" />
        </div>
      </div>
      <div class="action-buttons-list">
        <router-link
          :to="useGetLocalizedPath(`customer/${page}${slug}`)"
          target="_blank"
        >
          <SpaceActionButton
            icon="fa-solid fa-eye fa-sm"
            :name="$t(`${page}.side_actions.button_label_preview`)"
            @click="preview"
          />
        </router-link>
        <SpaceActionButton
          v-if="isActive"
          icon="fa-solid fa-share fa-sm"
          :name="$t(`${page}.side_actions.button_label_share`)"
          @click="$emit('open-share')"
        />
      </div>
    </div>
    <div v-if="isUpdateAllowed" class="other-actions">
      <div class="label">
        {{ $t(`${page}.side_actions.other_actions`) }}
      </div>
      <div class="action-buttons-list">
        <SpaceActionButton
          v-if="!isActive && page !== 'venue'"
          id="space-activation"
          :class="[
            'space-status',
            { 'should-change-status': shouldChangeStatus }
          ]"
          icon="fa-solid fa-toggle-on fa-sm"
          :name="$t(`${page}.side_actions.button_label_activate`)"
          :description="
            $t(`${page}.side_actions.button_description_activate`)
          "
          @click="activate"
        />
        <SpaceActionButton
          v-if="isActive && page !== 'venue'"
          id="space-deactivation"
          :class="[
            'space-status',
            { 'should-change-status': shouldChangeStatus }
          ]"
          icon="fa-solid fa-toggle-off fa-sm"
          :name="$t(`${page}.side_actions.button_label_deactivate`)"
          :description="
            $t(`${page}.side_actions.button_description_deactivate`)
          "
          @click="deactivate"
        />
        <SpaceActionButton
          icon="fa-solid fa-trash fa-sm"
          :name="$t(`${page}.side_actions.button_label_remove`)"
          :description="
            $t(`${page}.side_actions.button_description_remove`)
          "
          :danger="true"
          @click="trash"
        />
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  computed,
  onMounted,
  SetupContext
} from '@vue/composition-api';
import SpaceActionButton from '@/shared/components/SpaceActionButton.vue';
import UnderConstruction from '@/shared/components/UnderConstruction.vue';
import { RoleType } from '@/generated-types/graphql.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';

export default defineComponent({
  components: {
    SpaceActionButton,
    UnderConstruction
  },
  props: {
    page: {
      type: String,
      default: 'venue'
    },
    isActive: {
      type: Boolean,
      default: true
    },
    slug: {
      type: String,
      default: 'test'
    }
  },
  setup(_: any, context: SetupContext) {
    const { root, emit } = context;
    const constructionsPopupVisible = ref<boolean>(false);

    const statusParam = computed(() => root.$route.query.status);
    const shouldChangeStatus = ref<boolean>(false);

    onMounted(() => {
      if (statusParam.value) {
        shouldChangeStatus.value = true;
        root.$scrollTo('.space-status', 1500, {
          offset: -100
        });
      }
    });

    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);
    const isUpdateAllowed = computed(
      () => user.value?.role_type !== RoleType.VenueManager
    );

    const preview = () => emit('onPreview');

    const activate = () => {
      if (isUpdateAllowed.value) {
        shouldChangeStatus.value = false;
        emit('onActivate');
      }
    };

    const deactivate = () => {
      if (isUpdateAllowed.value) {
        shouldChangeStatus.value = false;
        emit('onDeactivate');
      }
    };

    const trash = () => {
      if (isUpdateAllowed.value) {
        emit('onTrash');
      }
    };

    return {
      constructionsPopupVisible,
      isUpdateAllowed,
      shouldChangeStatus,
      activate,
      deactivate,
      preview,
      trash,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.listing {
  &__wrapper {
    @media #{var.$small} {
      display: flex;
    }
  }
}

.actions {
  .should-change-status {
    cursor: pointer;
    box-shadow: 0 0 0 rgba(100, 169, 44, 0.5);
    animation: pulse 2s infinite;
  }
  .should-change-status:hover {
    animation: none;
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

  .label {
    color: var.$dark-2;
    font-weight: bold;
    font-size: 12px;
    line-height: 18px;
    letter-spacing: 0.6px;
    text-transform: uppercase;
    margin-bottom: 15px;
  }

  .listing-status {
    display: flex;
    height: 27px;
    width: max-content;
    padding: 0 5px 0 8px;
    border: var.$border-1-gray;
    border-radius: 4px;
    margin: 0 0 25px 0;
    flex-direction: row;
    align-items: center;

    @media #{var.$small} {
      height: 18px;
      margin: 0 0 25px 10px;
      padding: 0 0 0 0;
      border-radius: 0;
      border: none;
    }

    > div {
      display: flex;
      flex-direction: column;
      justify-content: center;
      font-weight: 500;
      font-size: 14px;
      line-height: 20px;
    }

    .icon {
      padding-left: 7px;
      color: var.$blue-1;
    }
  }

  .other-actions {
    margin-top: 28px;
  }
}
</style>
