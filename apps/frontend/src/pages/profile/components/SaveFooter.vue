<template>
  <div class="footer-save">
    <div v-if="isChanged() && !isSaved()">
      <span class="footer-save-label">{{
        $t(`${page}.footer.save_label`)
      }}</span>
      <div class="footer-save-control">
        <WMButton
          data-gtm="revert_changes_button"
          small
          color="accent"
          icon-class-name="fa-solid fa-xmark fa-xs"
          @click="onRevert"
        >
          <span style="margin-left: 5px">{{
            $t(`${page}.footer.revert_changes`)
          }}</span>
        </WMButton>
        <WMButton
          data-gtm="save_changes_button"
          :disabled="disabled"
          small
          icon-class-name="fa-solid fa-check fa-xs"
          @click="onSave"
        >
          <span style="margin-left: 5px">{{
            $t(`${page}.footer.save_changes`)
          }}</span>
        </WMButton>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, watch, SetupContext } from '@vue/composition-api';
import { useToast } from 'vue-toastification/composition';

export default defineComponent({
  props: {
    onRevert: {
      type: Function,
      default: () => {}
    },
    onSave: {
      type: Function,
      default: () => {}
    },
    onClose: {
      type: Function,
      default: () => {}
    },
    isChanged: {
      type: Function,
      default: () => {}
    },
    isSaved: {
      type: Function,
      default: () => {}
    },
    disabled: {
      type: Boolean,
      default: false
    },
    page: {
      type: String,
      default: 'profile'
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const toast = useToast();

    watch(
      () => props.isSaved(),
      val => {
        if (val) {
          toast.success(root.$i18n.t(`${props.page}.footer.close_label`));
          props.onClose();
        }
      }
    );
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.footer-save {
  > div {
    z-index: 999;
    display: flex;
    position: fixed;
    bottom: 0;
    left: 0;
    background-color: var.$white;
    padding: 17px 24px 15px 28px;
    justify-content: space-between;
    align-items: center;
    width: 100%;
    box-sizing: border-box;
    box-shadow: var.$shadow-dark-3;

    @media #{var.$small} {
      justify-content: center;
    }
  }
  .saved {
    margin: 0 40px 27px;
    width: calc(100% - 80px);
    background-color: var.$blue-1;
    border-radius: 4px;
    box-shadow: 0 4px 18px rgba(0, 159, 227, 0.2);
    color: var.$white;

    &-close-icon {
      font-size: 20px;
      cursor: pointer;
    }
  }
  &-label {
    @include mixins.font-18px-24lh-Regular;

    @media #{var.$small} {
      display: none;
    }
  }
  &-control {
    display: flex;

    @media #{var.$small} {
      width: 100%;
      justify-content: space-around;
    }
    .accent {
      margin: 0 10px 0 12px;
    }
  }
}
</style>
