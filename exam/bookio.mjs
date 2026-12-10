// Neutral workbook I/O for the tool-assisted panel. The JSON contains only contestant-written cells.
import fs from "node:fs/promises";
const {Workbook,FileBlob,SpreadsheetFile}=await import(process.env.XLEVAL_ARTIFACT_MODULE);
const [template,edits,out]=process.argv.slice(2);
if(!template||!edits||!out)throw Error("Usage: node.cmd bookio.mjs template.xlsx edits.json submission.xlsx");
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(template));
const patches=JSON.parse((await fs.readFile(edits,"utf8")).replace(/^\uFEFF/,""));
const names=new Set(wb.worksheets.items.map(s=>s.name));
for(const p of patches){if(!names.has(p.sheet)){wb.worksheets.add(p.sheet);names.add(p.sheet);}}
for(const p of patches){
 const target=wb.worksheets.getItem(p.sheet).getRange(p.range);
 if(p.formulas)target.formulas=p.formulas;else if(p.values)target.values=p.values;else throw Error("Need values or formulas");
}
const temp=out+".pending.xlsx";await (await SpreadsheetFile.exportXlsx(wb)).save(temp);await fs.rename(temp,out);
