<template>
  <div class="wrapper">
    <div :class="['box', { active: fullMode }]" @click="$emit('click', $event)">
      <span class="icon"><i :class="iconClass" /></span>
      <span class="title">
        <slot />
      </span>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  name: 'CustomButton',
  props: {
    iconClass: {
      type: String,
      default: ''
    },
    title: {
      type: String,
      default: ''
    },
    fullMode: {
      type: Boolean,
      default: false
    }
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.wrapper {
  padding: 0;
  max-width: 200px;
  &:hover {
    .box {
      width: 165px;
      border-radius: 10px;
      border-color: var.$blue-1;
      -webkit-box-shadow: 0 0 10px 3px var.$blue-3;
      box-shadow: 0 0 10px 3px var.$blue-3;
      @media #{var.$small} {
        width: 30px;
      }
    }
    .title {
      display: block;
    }
  }
}

.box {
  display: flex;
  justify-content: center;
  height: 17px;
  cursor: pointer;
  background-color: var.$blue-1;
  color: var.$white;
  width: 30px;
  float: left;
  border: 2px solid var.$white;
  padding: 15px 10px;
  border-radius: 50%;
  transition: 0.5s;
  @include mixins.font-16px-22lh-Medium;
}

.active {
  width: 165px;
  border-radius: 10px;
  @media #{var.$small} {
    width: 30px;
    border-radius: 50%;
  }
  .title {
    display: block;
    @media #{var.$small} {
      display: none;
    }
  }
}

.title {
  display: none;
  padding: 0 10px;
  white-space: nowrap;
  overflow: hidden;
  transition: 1.5s;
}

.icon {
  font-size: 28px;
  margin-top: -7px;
}
</style>
