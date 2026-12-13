import React, { useState } from "react";
import { View, Text, TextInput, ScrollView, StyleSheet } from "react-native";
import { api } from "../api";
import PrimaryButton from "../components/PrimaryButton";

export default function ChatScreen() {
  const [message,setMessage]=useState("");
  const [mobile,setMobile]=useState("");
  const [reply,setReply]=useState("");
  const [busy,setBusy]=useState(false);
  async function send(){
    if(!message.trim()) return;
    try { setBusy(true); const r:any=await api.chat("retail-mobile-session",message,mobile||undefined); setReply(typeof r.response==="string"?r.response:JSON.stringify(r.response ?? r.data ?? r,null,2)); setMessage(""); }
    catch(e:any){setReply((e as Error).message);}
    finally{setBusy(false);}
  }
  return <View style={styles.container}>
    <Text style={styles.heading}>Retail AI Assistant</Text>
    <Text style={styles.hint}>Ask about stock, pickup, exchanges or supplier deliveries. Transactional actions should still be completed in their dedicated workflows.</Text>
    <TextInput style={styles.input} placeholder="Mobile number (optional)" value={mobile} onChangeText={setMobile}/>
    <ScrollView style={styles.reply}><Text selectable>{reply || "Assistant responses will appear here."}</Text></ScrollView>
    <TextInput style={styles.input} multiline placeholder="Type your retail question..." value={message} onChangeText={setMessage}/>
    <PrimaryButton title="Send Message" onPress={send} loading={busy}/>
  </View>;
}
const styles=StyleSheet.create({container:{flex:1,padding:18,backgroundColor:"#f8fafc"},heading:{fontSize:24,fontWeight:"bold",marginBottom:8},hint:{color:"#64748b",marginBottom:12},input:{backgroundColor:"white",borderWidth:1,borderColor:"#cbd5e1",borderRadius:8,padding:12,marginVertical:6},reply:{flex:1,backgroundColor:"white",padding:14,borderRadius:10,marginVertical:8}});
