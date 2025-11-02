export default async function (promise: Promise<any>): Promise<any> {
  const res = await promise;
  return res.status === 200 ? res.json() : false;
}
