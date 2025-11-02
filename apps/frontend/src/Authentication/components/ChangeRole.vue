<template>
  <span class="role-change-button" @click.stop="$emit('click')">
    <i class="fa-solid fa-arrow-right-arrow-left fa-sm" />
    <span style="margin-left: 15px">{{
      $tc('signup.selected_role', roleNumber)
    }}</span>
  </span>
</template>

<script lang="ts">
import { computed, defineComponent } from '@vue/composition-api';

export default defineComponent({
  props: {
    accountRole: {
      type: String,
      default: ''
    }
  },
  setup(props) {
    return {
      roleNumber: computed(() => +(props.accountRole === 'VENDOR'))
    };
  }
});
</script>

<style lang="scss" scoped>
.role-change-button {
  display: inline-block;
  margin-bottom: 15px;
  margin-top: 15px;

  &:hover {
    cursor: pointer;
    text-decoration: underline;
  }
}
</style>
