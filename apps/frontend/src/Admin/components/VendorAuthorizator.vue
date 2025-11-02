<script lang="ts">
import { defineComponent, SetupContext, reactive } from '@vue/composition-api';
import {
  useGetVendorTokensQuery,
  Account,
  GetVendorTokensQuery,
  GetVendorTokensQueryVariables
} from '@/generated-types/graphql.types';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import { ApolloQueryResult } from 'apollo-client/core/types';

export default defineComponent({
  props: {
    id: {
      type: Number,
      default: null
    }
  },
  setup(props, context: SetupContext) {
    const { emit } = context;

    const queryVariables = reactive<GetVendorTokensQueryVariables>({
      accountId: props.id
    });
    const {
      onResult
    }: UseQueryReturn<GetVendorTokensQuery, GetVendorTokensQueryVariables> =
      useGetVendorTokensQuery(queryVariables);

    onResult((result: ApolloQueryResult<GetVendorTokensQuery>) => {
      const vendorTokens: Account = result.data?.get_vendor_tokens;

      // WM-2769; bug causing saved storage data to confuse our admin users in thinking the vendor data is incorrect
      localStorage.clear();

      globalThis.$store?.dispatch('authentication/authorize', {
        accessToken: vendorTokens.access_token,
        refreshToken: vendorTokens.refresh_token
      });

      emit('authorized');
    });

    return {};
  }
});
</script>
