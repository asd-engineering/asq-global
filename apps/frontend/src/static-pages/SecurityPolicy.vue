<template>
  <div class="container">
    <h1>{{ $t('footer.security_policy.title') }}</h1>
    <h2>{{ $t('footer.security_policy.introduction.title') }}</h2>
    <p>{{ $t('footer.security_policy.introduction.content') }}</p>
    <h2>{{ $t('footer.security_policy.levels.title') }}</h2>
    <p>{{ $t('footer.security_policy.levels.content') }}</p>
    <h3>{{ $t('footer.security_policy.levels.level_one_title') }}</h3>
    <p>
      <b>{{ $t('footer.security_policy.definition') }}</b>
      {{ $t('footer.security_policy.levels.level_one_definition') }}
    </p>
    <p>
      <b>{{ $t('footer.security_policy.action') }}</b>
      {{ $t('footer.security_policy.levels.level_one_action') }}
    </p>
    <h3>{{ $t('footer.security_policy.levels.level_two_title') }}</h3>
    <p>
      <b>{{ $t('footer.security_policy.definition') }}</b>
      {{ $t('footer.security_policy.levels.level_two_definition') }}
    </p>
    <p>
      <b>{{ $t('footer.security_policy.action') }}</b>
      {{ $t('footer.security_policy.levels.level_two_action') }}
    </p>
    <h3>{{ $t('footer.security_policy.levels.level_three_title') }}</h3>
    <p>
      <b>{{ $t('footer.security_policy.definition') }}</b>
      {{ $t('footer.security_policy.levels.level_three_definition') }}
    </p>
    <p>
      <b>{{ $t('footer.security_policy.action') }}</b>
      {{ $t('footer.security_policy.levels.level_three_action') }}
    </p>
    <h3>{{ $t('footer.security_policy.levels.level_four_title') }}</h3>
    <p>
      <b>{{ $t('footer.security_policy.definition') }}</b>
      {{ $t('footer.security_policy.levels.level_four_definition') }}
    </p>
    <p>
      <b>{{ $t('footer.security_policy.action') }}</b>
      {{ $t('footer.security_policy.levels.level_four_action') }}
    </p>
    <h3>{{ $t('footer.security_policy.levels.level_five_title') }}</h3>
    <p>
      <b>{{ $t('footer.security_policy.definition') }}</b>
      {{ $t('footer.security_policy.levels.level_five_definition') }}
    </p>
    <p>
      <b>{{ $t('footer.security_policy.action') }}</b>
      {{ $t('footer.security_policy.levels.level_five_action') }}
    </p>
    <h2>{{ $t('footer.security_policy.requirements.title') }}</h2>
    <p>{{ $t('footer.security_policy.requirements.content') }}</p>
    <ul>
      <li>{{ $t('footer.security_policy.requirements.requirement_one') }}</li>
      <li>{{ $t('footer.security_policy.requirements.requirement_two') }}</li>
      <li>{{ $t('footer.security_policy.requirements.requirement_three') }}</li>
      <li>{{ $t('footer.security_policy.requirements.requirement_four') }}</li>
    </ul>
    <h2>{{ $t('footer.security_policy.confidentiality.title') }}</h2>
    <p>{{ $t('footer.security_policy.confidentiality.content') }}</p>
    <h2>{{ $t('footer.security_policy.conclusion.title') }}</h2>
    <p>{{ $t('footer.security_policy.conclusion.content') }}</p>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  name: 'SecurityPolicy'
});
</script>

<style lang="scss" scoped>
.container {
  text-align: left;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: center;
  padding: 20px 24px 30px 24px;

  h1 {
    font-weight: bold;
  }

  h2 {
    margin-top: 20px;
  }

  h3 {
    margin-top: 20px;
    font-style: italic;
  }

  p {
    margin-top: 20px;
  }

  ul {
    margin-top: 15px;
    list-style-type: disc;
    padding-left: 20px;
  }
}
</style>
