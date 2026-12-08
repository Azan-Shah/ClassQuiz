export class AccountRequestError extends Error {
	constructor(public status: number) {
		super('The account request failed.');
	}
}

export async function account_request(path: string, method = 'GET', body?: object) {
	const response = await fetch('/api/v1/users/' + path, {
		method,
		...(body ? { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {})
	});
	if (!response.ok) throw new AccountRequestError(response.status);
	return response;
}

export async function account_data<T>(path: string, method?: string, body?: object): Promise<T> {
	return (await account_request(path, method, body)).json();
}
