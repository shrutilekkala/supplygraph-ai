import {expect,test} from '@playwright/test';
import {mkdir} from 'node:fs/promises';
import {resolve} from 'node:path';

const screenshots=resolve(process.cwd(),'../docs/screenshots');
test.beforeAll(async()=>mkdir(screenshots,{recursive:true}));

test('natural-language network scenario returns measured plan',async({page})=>{
 const browserErrors:string[]=[];page.on('console',message=>{if(message.type()==='error')browserErrors.push(message.text())});
 await page.goto('/');await page.getByRole('button',{name:'AI planner',exact:true}).click();
 await expect(page.getByRole('heading',{name:'Multi-echelon AI planner'})).toBeVisible();
 await expect(page.getByText('99.8%')).toBeVisible({timeout:20_000});
 await page.getByLabel('Planning request').fill('Demand increases by 30% and Factory A is delayed by seven days. Compare alternate factory landed cost and redistribute inventory.');
 await page.getByRole('button',{name:'Analyze scenario'}).click();
 await expect(page.getByText('130% demand · 7-day supplier delay')).toBeVisible({timeout:20_000});
 await expect(page.getByText(/constraint violations/)).toBeVisible();
 expect(browserErrors).toEqual([]);expect(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth)).toBeFalsy();
 await page.screenshot({path:resolve(screenshots,'m5-network-planner.png'),fullPage:true});
});
