package com.lucyniubi.agent

import android.os.Bundle
import android.content.Context
import android.content.IntentFilter
import android.os.BatteryManager
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.widget.*
import androidx.appcompat.app.AppCompatActivity
import androidx.work.*
import okhttp3.*
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.MediaType.Companion.toMediaType
import org.json.JSONObject
import java.io.IOException
import java.util.concurrent.TimeUnit

class MainActivity : AppCompatActivity() {
    private val prefs by lazy { getSharedPreferences("agent", Context.MODE_PRIVATE) }
    private val client = OkHttpClient.Builder().callTimeout(20, TimeUnit.SECONDS).build()
    private lateinit var server: EditText
    private lateinit var code: EditText
    private lateinit var deviceName: EditText
    private lateinit var status: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val layout = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(32,40,32,24) }
        layout.addView(TextView(this).apply { text = "lucyniubi1.0 Agent"; textSize = 24f })
        layout.addView(TextView(this).apply { text = "设备注册与状态同步。请确认公司设备管理说明后继续。" })
        server = EditText(this).apply { hint = "服务器 HTTPS 地址，例如 https://your-domain" }
        code = EditText(this).apply { hint = "一次性绑定码" }
        deviceName = EditText(this).apply { hint = "设备名称，例如 TEST-001" }
        status = TextView(this).apply { text = "尚未绑定设备" }
        layout.addView(server); layout.addView(code); layout.addView(deviceName)
        layout.addView(Button(this).apply { text = "阅读并同意后绑定设备"; setOnClickListener { bindDevice() } })
        layout.addView(status)
        setContentView(layout)
        server.setText(prefs.getString("server", ""))
        if (prefs.contains("device_token")) { status.text = "设备已绑定；等待状态同步"; scheduleHeartbeat() }
    }

    private fun bindDevice() {
        val base = server.text.toString().trim().trimEnd('/')
        val pairing = code.text.toString().trim()
        val name = deviceName.text.toString().trim()
        if (!base.startsWith("https://") || pairing.isBlank() || name.isBlank()) {
            status.text = "请填写 HTTPS 服务器地址、绑定码和设备名称"; return
        }
        val payload = JSONObject().put("code", pairing).put("name", name)
            .put("model", android.os.Build.MANUFACTURER + " " + android.os.Build.MODEL)
            .put("android_version", android.os.Build.VERSION.RELEASE)
        val req = Request.Builder().url("$base/api/devices/register")
            .post(payload.toString().toRequestBody("application/json".toMediaType())).build()
        client.newCall(req).enqueue(object : Callback {
            override fun onFailure(call: Call, e: IOException) { runOnUiThread { status.text = "连接失败：" + e.message } }
            override fun onResponse(call: Call, response: Response) {
                val body = response.body?.string().orEmpty()
                if (!response.isSuccessful) { runOnUiThread { status.text = "绑定失败：" + body }; return }
                val obj = JSONObject(body)
                prefs.edit().putString("server", base).putString("device_token", obj.getString("device_token")).apply()
                runOnUiThread { status.text = "绑定成功，已开始同步基础设备状态"; scheduleHeartbeat() }
            }
        })
    }

    private fun scheduleHeartbeat() {
        val work = PeriodicWorkRequestBuilder<HeartbeatWorker>(15, TimeUnit.MINUTES).build()
        WorkManager.getInstance(this).enqueueUniquePeriodicWork("lucyniubi-heartbeat", ExistingPeriodicWorkPolicy.UPDATE, work)
    }
}

class HeartbeatWorker(ctx: Context, params: WorkerParameters) : Worker(ctx, params) {
    override fun doWork(): Result {
        val prefs = applicationContext.getSharedPreferences("agent", Context.MODE_PRIVATE)
        val base = prefs.getString("server", null) ?: return Result.failure()
        val token = prefs.getString("device_token", null) ?: return Result.failure()
        val batteryIntent = applicationContext.registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
        val level = batteryIntent?.getIntExtra(BatteryManager.EXTRA_LEVEL, -1) ?: -1
        val scale = batteryIntent?.getIntExtra(BatteryManager.EXTRA_SCALE, 100) ?: 100
        val battery = if (level >= 0 && scale > 0) level * 100 / scale else -1
        val cm = applicationContext.getSystemService(Context.CONNECTIVITY_SERVICE) as ConnectivityManager
        val caps = cm.getNetworkCapabilities(cm.activeNetwork)
        val network = when {
            caps?.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) == true -> "Wi-Fi"
            caps?.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR) == true -> "移动网络"
            else -> "未知"
        }
        val json = JSONObject().put("battery", battery).put("network", network)
            .put("model", android.os.Build.MANUFACTURER + " " + android.os.Build.MODEL)
            .put("android_version", android.os.Build.VERSION.RELEASE)
        val request = Request.Builder().url("$base/api/devices/heartbeat")
            .header("Authorization", "Bearer $token")
            .post(json.toString().toRequestBody("application/json".toMediaType())).build()
        return try { OkHttpClient().newCall(request).execute().use { if (it.isSuccessful) Result.success() else Result.retry() } }
        catch (_: Exception) { Result.retry() }
    }
}
