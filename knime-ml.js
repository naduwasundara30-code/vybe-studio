
/* VYBE Studio — free KNIME CSV exchange. Model training happens in KNIME Desktop. */
(() => {
  const $ = (s) => document.querySelector(s);
  const esc = (v) => String(v ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const templates = {
    "customer-training": ["customer_id","age","purchases_90d","total_spend_90d","previous_clicks_90d","engagement_score","campaign_emails_30d","responded"],
    "customer-scoring": ["customer_id","age","purchases_90d","total_spend_90d","previous_clicks_90d","engagement_score","campaign_emails_30d"],
    "campaign-training": ["campaign_id","budget","planned_impressions","audience_size","average_order_value","revenue"],
    "campaign-scoring": ["campaign_id","budget","planned_impressions","audience_size","average_order_value"]
  };
  function status(msg,bad=false){const n=$("#mlStatus");if(n){n.textContent=msg;n.style.color=bad?"#B23B2E":"var(--green)";}}
  function download(name,text,type="text/csv;charset=utf-8"){
    const url=URL.createObjectURL(new Blob([text],{type}));const a=document.createElement("a");
    a.href=url;a.download=name;a.click();URL.revokeObjectURL(url);
  }
  function table(rows){
    if(!rows.length)return "";
    const cols=Object.keys(rows[0]);
    return "<p><b>"+rows.length.toLocaleString()+"</b> rows imported · showing up to 100</p><div class='table-wrap'><table><thead><tr>"+
      cols.map(c=>"<th>"+esc(c)+"</th>").join("")+"</tr></thead><tbody>"+
      rows.slice(0,100).map(r=>"<tr>"+cols.map(c=>"<td>"+esc(r[c])+"</td>").join("")+"</tr>").join("")+
      "</tbody></table></div>";
  }
  function parseCsv(file,done){
    if(!file)return;if(!window.Papa){status("CSV parser unavailable. Reload and try again.",true);return;}
    Papa.parse(file,{header:true,dynamicTyping:true,skipEmptyLines:true,complete:r=>{
      if(r.errors?.length){status("CSV error: "+r.errors[0].message,true);return;}
      const rows=(r.data||[]).filter(x=>Object.values(x).some(v=>v!==null&&v!==""));
      if(!rows.length){status("CSV has no data rows.",true);return;}done(rows);
    },error:e=>status("Could not read CSV: "+e.message,true)});
  }
  document.querySelectorAll("[data-ml-template]").forEach(b=>b.addEventListener("click",()=>{
    const key=b.dataset.mlTemplate,cols=templates[key];if(cols)download("vybe_"+key.replaceAll("-","_")+"_template.csv",cols.join(",")+"\n");
  }));
  [["mlSegmentsCsv","mlSegmentsResults","K-Means segments"],["mlResponsesCsv","mlResponsesResults","Logistic Regression predictions"],["mlRevenueCsv","mlRevenueResults","Linear Regression forecasts"]].forEach(([input,out,label])=>{
    $("#"+input)?.addEventListener("change",e=>parseCsv(e.target.files?.[0],rows=>{
      $("#"+out).innerHTML=table(rows);status(label+" imported successfully ("+rows.length+" rows).");
    }));
  });
  $("#mlMetricsFile")?.addEventListener("change",async e=>{
    const file=e.target.files?.[0];if(!file)return;
    try{
      const meta=JSON.parse(await file.text());if(!meta.models)throw new Error("Expected a JSON object with a models property.");
      const m=meta.models;
      const cards=[
        ["K-Means",[["Clusters",m.kmeans?.clusters],["Silhouette",m.kmeans?.silhouette],["Customer rows",meta.training_rows?.customers]]],
        ["Logistic Regression",[["Accuracy",m.logistic_regression?.accuracy],["Precision",m.logistic_regression?.precision],["Recall",m.logistic_regression?.recall],["F1",m.logistic_regression?.f1],["ROC-AUC",m.logistic_regression?.roc_auc]]],
        ["Linear Regression",[["MAE",m.linear_regression?.mae],["RMSE",m.linear_regression?.rmse],["R²",m.linear_regression?.r2],["Campaign rows",meta.training_rows?.campaigns]]]
      ];
      $("#mlMetrics").innerHTML=cards.map(([title,items])=>"<div class='card'><h3>"+title+"</h3>"+items.map(([k,v])=>"<p><span class='muted'>"+k+":</span> <b>"+esc(v??"—")+"</b></p>").join("")+"</div>").join("");
      status("Model evaluation metrics imported · data origin: "+(meta.data_origin||"not specified"));
    }catch(err){status("Could not import metrics: "+err.message,true);}
  });
  window.renderKnimeML=()=>{};
  status("Ready. Download the data templates and follow the KNIME workflow guide.");
})();
